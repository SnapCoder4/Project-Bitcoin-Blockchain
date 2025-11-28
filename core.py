import hashlib
import json
import time
from ecdsa import SigningKey, SECP256k1

# ================== UTIL ==================


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def pretty_utxo_dict(utxo):
    """
    Ubah dict UTXO {(txid, idx): {...}} menjadi dict dengan key "txid:idx"
    supaya lebih enak ditampilkan di UI.
    """
    printable = {}
    for (txid, idx), v in utxo.items():
        printable[f"{txid}:{idx}"] = v
    return printable


def get_balance(address: str) -> float:
    total = 0.0
    for (_txid, _idx), utxo in utxo_set.items():
        if utxo["address"] == address:
            total += utxo["amount"]
    return total


# ================== KEYPAIR & ADDRESS ==================


def create_keypair():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    pub_bytes = vk.to_string()
    address = sha256_bytes(pub_bytes)[:20]  # address pendek
    return sk, vk, address


# 3 pihak: Buyer, Seller, Marketplace
buyer_sk, buyer_vk, buyer_addr = create_keypair()
seller_sk, seller_vk, seller_addr = create_keypair()
market_sk, market_vk, market_addr = create_keypair()

address_to_vk = {
    buyer_addr: buyer_vk,
    seller_addr: seller_vk,
    market_addr: market_vk,
}


# ================== UTXO & GENESIS ==================

# {(txid,index): {"address":..., "amount":...}}
utxo_set = {}

# list of blocks
blockchain = []

# mempool: list transaksi yang sudah valid, tapi belum dimasukkan ke block
mempool = []  # list[dict]


def create_genesis_utxo():
    """
    Genesis: 1 BTC ke Buyer.
    """
    genesis_tx = {
        "inputs": [],
        "outputs": [
            {"address": buyer_addr, "amount": 1.0}
        ],
        "info": "genesis",
    }
    tx_json = json.dumps(genesis_tx, sort_keys=True)
    txid = sha256_str(tx_json)

    utxo_set[(txid, 0)] = {
        "address": buyer_addr,
        "amount": 1.0,
    }
    return txid, genesis_tx


genesis_txid, genesis_tx = create_genesis_utxo()


# ================== TRANSAKSI & MULTISIGN ==================


def select_utxos_for_amount(owner_addr, amount_needed, fee):
    """
    Pilih UTXO milik owner_addr sampai cukup untuk amount + fee.
    (Belum mempertimbangkan konflik antar TX dalam mempool — sederhana saja.)
    """
    selected = []
    total = 0.0
    for (txid, idx), utxo in utxo_set.items():
        if utxo["address"] == owner_addr:
            selected.append((txid, idx, utxo["amount"]))
            total += utxo["amount"]
            if total >= amount_needed + fee:
                break
    if total < amount_needed + fee:
        raise ValueError("Saldo tidak cukup")
    return selected, total


def create_payment_tx(sender_addr, receiver_addr, amount, fee, required_signers):
    """
    Buat transaksi UTXO:
    - inputs diambil dari UTXO sender
    - output ke receiver
    - kalau ada kembalian, balik ke sender
    - simpan 'sender' di tx untuk keperluan explorer
    """
    selected, total_input = select_utxos_for_amount(sender_addr, amount, fee)

    inputs = []
    for txid, idx, _amt in selected:
        inputs.append({"txid": txid, "index": idx})

    outputs = [{"address": receiver_addr, "amount": amount}]
    change = total_input - amount - fee
    if change > 0:
        outputs.append({"address": sender_addr, "amount": round(change, 8)})

    tx_core = {
        "inputs": inputs,
        "outputs": outputs,
        "required_signers": required_signers,
        "fee": fee,
        "sender": sender_addr,
    }
    tx_json = json.dumps(tx_core, sort_keys=True)
    txid = sha256_str(tx_json)
    tx_core["txid"] = txid
    tx_core["signatures"] = {}
    return tx_core


def sign_tx(tx, signer_addr, sk: SigningKey):
    """
    Tanda tangan txid pakai private key.
    """
    txid = tx["txid"]
    sig = sk.sign(txid.encode())
    tx["signatures"][signer_addr] = sig.hex()


def verify_single_signature(txid, signer_addr, sig_hex):
    """
    Verifikasi 1 signature berdasarkan address → public key.
    """
    if signer_addr not in address_to_vk:
        return False
    vk = address_to_vk[signer_addr]
    try:
        return vk.verify(bytes.fromhex(sig_hex), txid.encode())
    except Exception:
        return False


def verify_tx(tx, sender_addr):
    """
    Validasi transaksi:
    - sender di tx cocok
    - semua input UTXO milik sender & masih ada
    - total input >= total output + fee
    - signature multisign 2-of-3 minimal 2 valid
    """
    if tx.get("sender") and tx["sender"] != sender_addr:
        print("Sender di tx tidak cocok dengan parameter")
        return False

    # cek UTXO input
    total_input = 0.0
    for inp in tx["inputs"]:
        key = (inp["txid"], inp["index"])
        if key not in utxo_set:
            print("UTXO tidak ditemukan:", key)
            return False
        utxo = utxo_set[key]
        if utxo["address"] != sender_addr:
            print("UTXO bukan milik sender")
            return False
        total_input += utxo["amount"]

    # cek saldo cukup
    total_output = sum(o["amount"] for o in tx["outputs"])
    if total_input < total_output + tx["fee"]:
        print("Total input kurang dari output + fee")
        return False

    # cek multisign 2-of-3
    txid = tx["txid"]
    sigs = tx["signatures"]
    valid_count = 0
    for addr in tx["required_signers"]:
        if addr in sigs and verify_single_signature(txid, addr, sigs[addr]):
            valid_count += 1

    if valid_count < 2:
        print("Multisign tidak cukup, valid:", valid_count)
        return False

    return True


def apply_tx_to_utxo(tx):
    """
    Terapkan transaksi ke UTXO set:
    - input dihapus
    - output ditambahkan
    """
    for inp in tx["inputs"]:
        key = (inp["txid"], inp["index"])
        utxo_set.pop(key, None)

    for idx, out in enumerate(tx["outputs"]):
        utxo_set[(tx["txid"], idx)] = {
            "address": out["address"],
            "amount": out["amount"],
        }


# ================== BLOCKCHAIN & POW ==================

# boleh dikurangi jadi "000" kalau mining terlalu berat
DIFFICULTY_PREFIX = "0000"


def compute_block_hash(block_header):
    header_json = json.dumps(block_header, sort_keys=True)
    return sha256_str(header_json)


def mine_block(transactions, prev_hash, index):
    """
    Simple Proof of Work:
    cari nonce sampai hash(header) diawali DIFFICULTY_PREFIX.
    """
    nonce = 0
    while True:
        header = {
            "index": index,
            "prev_hash": prev_hash,
            "timestamp": time.time(),
            "nonce": nonce,
            "txids": [tx["txid"] for tx in transactions],
        }
        h = compute_block_hash(header)
        if h.startswith(DIFFICULTY_PREFIX):
            block = {
                "header": header,
                "hash": h,
                "transactions": transactions,
            }
            return block
        nonce += 1


# genesis block (trusted root, tanpa PoW)
genesis_block = {
    "header": {
        "index": 0,
        "prev_hash": "0" * 64,
        "timestamp": time.time(),
        "nonce": 0,
        "txids": [genesis_txid],
    },
    "hash": sha256_str(genesis_txid),
    "transactions": [genesis_tx],
}
blockchain.append(genesis_block)


def is_chain_valid():
    """
    Validasi chain:
    - prev_hash konsisten
    - hash = compute_block_hash(header)
    - hash memenuhi DIFFICULTY_PREFIX (kecuali genesis)
    """
    if len(blockchain) <= 1:
        return True

    for i in range(1, len(blockchain)):
        prev = blockchain[i - 1]
        curr = blockchain[i]

        if curr["header"]["prev_hash"] != prev["hash"]:
            print("prev_hash tidak cocok di block", i)
            return False

        recalculated = compute_block_hash(curr["header"])
        if recalculated != curr["hash"]:
            print("hash block tidak cocok di index", i)
            return False

        if not curr["hash"].startswith(DIFFICULTY_PREFIX):
            print("Block tidak memenuhi difficulty di index", i)
            return False

    return True


# ================== MEMPOOL ==================


def add_to_mempool(tx: dict):
    """
    Tambahkan transaksi valid ke mempool.
    (Di sini belum dicek konflik double spend antar TX di mempool.)
    """
    mempool.append(tx)


def clear_mempool():
    mempool.clear()
