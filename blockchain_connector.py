import json
import os
from pathlib import Path

import requests
from hexbytes import HexBytes
from web3 import Web3

# Folder utama proyek
BASE_DIR = Path(__file__).resolve().parent

# Lokasi file deployment dan ABI.
# ABI diutamakan dari folder abi/ karena folder artifacts/ tidak ikut
# di-commit (di-.gitignore), sehingga tidak tersedia di Streamlit Cloud.
DEPLOYMENT_PATH = BASE_DIR / "deployment.json"

ABI_CANDIDATES = (
    BASE_DIR / "abi" / "AmalTransparan.json",
    BASE_DIR
    / "artifacts"
    / "contracts"
    / "AmalTransparan.sol"
    / "AmalTransparan.json",
    # Cadangan dari pekerjaan tim (sesuai contoh struktur di modul).
    BASE_DIR / "contracts" / "Contract.json",
)


def _secret(nama, default=None):
    """Ambil nilai dari environment, lalu Streamlit secrets, lalu default."""
    nilai_env = os.getenv(nama)
    if nilai_env is not None:
        return nilai_env

    try:
        import streamlit as st

        if nama in st.secrets:
            return st.secrets[nama]
    except Exception:
        # Streamlit secrets tidak selalu tersedia (mis. saat dijalankan
        # sebagai skrip Python biasa).
        pass

    return default


def _baca_deployment():
    if not DEPLOYMENT_PATH.exists():
        return {}

    with open(DEPLOYMENT_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


DEPLOYMENT = _baca_deployment()

# Konfigurasi koneksi.
# Untuk Sepolia: isi SEPOLIA_RPC_URL dan CONTRACT_ADDRESS di secrets/env.
# Untuk Hardhat Local: nilai default di bawah akan dipakai.
CONTRACT_ADDRESS = (
    _secret("CONTRACT_ADDRESS", None)
    or DEPLOYMENT.get("address")
)

_chain_id_secret = _secret("CHAIN_ID", None)
CHAIN_ID = int(
    _chain_id_secret
    if _chain_id_secret not in (None, "")
    else DEPLOYMENT.get("chainId", 31337)
)

# RPC publik hanya cadangan agar aplikasi tetap bisa membaca kontrak
# bila secrets belum diisi. Untuk riwayat event penuh, gunakan Alchemy.
_RPC_DEFAULT = (
    "https://ethereum-sepolia-rpc.publicnode.com"
    if CHAIN_ID == 11155111
    else "http://127.0.0.1:8545"
)

RPC_URL = (
    _secret("SEPOLIA_RPC_URL", None)
    or DEPLOYMENT.get("rpcUrl")
    or _RPC_DEFAULT
)

# Blok pertama saat kontrak di-deploy. Dipakai agar pembacaan event tidak
# dimulai dari blok 0 (mahal/ditolak oleh banyak RPC publik).
_deploy_block_secret = _secret("DEPLOY_BLOCK", None)
DEPLOY_BLOCK = int(
    DEPLOYMENT.get("deploymentBlock", 0)
    if _deploy_block_secret in (None, "", 0, "0")
    else _deploy_block_secret
)

# Ukuran rentang blok per eth_getLogs. Beberapa RPC gratis membatasi
# jumlah blok; nilainya bisa diatur lewat env/secrets LOG_CHUNK_SIZE.
LOG_CHUNK_SIZE = int(_secret("LOG_CHUNK_SIZE", 2000))

# RPC khusus pembacaan event (eth_getLogs). Alchemy free tier membatasi
# eth_getLogs hanya 10 blok per permintaan, sehingga riwayat event dibaca
# lewat RPC lain. Provider publik bisa berupa node "pruned" di region
# tertentu (PublicNode membalas error 4444 "pruned history unavailable"),
# jadi beberapa RPC dicoba berurutan sebelum menyerah.
_LOG_RPC_PUBLIK = {
    11155111: (
        "https://sepolia.gateway.tenderly.co",
        "https://ethereum-sepolia-rpc.publicnode.com",
    ),
}

LOG_RPC_URL = _secret("LOG_RPC_URL", None)

# API Blockscout dipakai sebagai sumber terakhir nomor blok dan hash
# transaksi bila semua RPC menolak eth_getLogs. Tidak butuh API key.
BLOCKSCOUT_API = _secret(
    "BLOCKSCOUT_API",
    "https://eth-sepolia.blockscout.com/api" if CHAIN_ID == 11155111 else None
)

# Batas rentang blok per eth_getLogs.
_CHUNK_MIN = 10

# Provider yang hanya sanggup rentang pendek (mis. Alchemy free tier: 10
# blok) tidak dipakai untuk riwayat panjang karena jumlah permintaannya
# terlalu banyak.
_CHUNK_MIN_SEJARAH = 500
_SEJARAH_PANJANG = 5000


def nama_jaringan(chain_id):
    if int(chain_id) == 11155111:
        return "Sepolia"
    if int(chain_id) == 31337:
        return "Hardhat Local"
    return f"Chain {chain_id}"


NAMA_JARINGAN = nama_jaringan(CHAIN_ID)


def _pilih_abi_path():
    for path in ABI_CANDIDATES:
        if path.exists():
            return path

    raise FileNotFoundError(
        "File ABI tidak ditemukan. Jalankan 'npx hardhat compile' "
        "lalu pastikan abi/AmalTransparan.json tersedia. "
        f"Lokasi yang dicari: {ABI_CANDIDATES}"
    )


def _nama_rpc(url):
    """Nama RPC untuk pesan error, tanpa menampilkan API key."""

    if "/v2/" in url:
        host, _, key = url.partition("/v2/")
        return f"{host}/v2/{key[:4]}***"

    return url


def _kandidat_rpc():
    """Daftar RPC yang dicoba berurutan sampai ada yang berhasil."""

    kandidat = []

    for url in (RPC_URL, LOG_RPC_URL, _RPC_DEFAULT):
        if url and url not in kandidat:
            kandidat.append(url)

    return kandidat


def hubungkan_blockchain():
    """Menghubungkan Python ke blockchain (Sepolia atau Hardhat Local)."""

    if not CONTRACT_ADDRESS:
        raise ValueError(
            "Alamat kontrak belum diatur. Isi CONTRACT_ADDRESS pada "
            "secrets/env atau deployment.json."
        )

    contract_address = Web3.to_checksum_address(CONTRACT_ADDRESS)

    abi_path = _pilih_abi_path()
    with open(abi_path, "r", encoding="utf-8") as file:
        data_artifact = json.load(file)

    w3 = None
    error_terakhir = None

    for url in _kandidat_rpc():
        calon = Web3(
            Web3.HTTPProvider(
                url,
                request_kwargs={"timeout": 15}
            )
        )

        try:
            if not calon.is_connected():
                raise ConnectionError("tidak terhubung")

            if calon.eth.chain_id != CHAIN_ID:
                raise ValueError(
                    f"Chain ID tidak sesuai. Seharusnya {CHAIN_ID} "
                    f"({NAMA_JARINGAN}), tetapi terhubung ke "
                    f"{calon.eth.chain_id}."
                )

            if len(calon.eth.get_code(contract_address)) == 0:
                raise ValueError(
                    "Smart contract tidak ditemukan pada alamat "
                    "deployment. Pastikan CONTRACT_ADDRESS sesuai "
                    "dengan jaringan yang aktif."
                )

        except Exception as error:
            error_terakhir = f"{_nama_rpc(url)} -> {error}"
            continue

        w3 = calon
        break

    if w3 is None:
        raise ConnectionError(
            "Blockchain tidak terhubung. Semua RPC gagal dicoba: "
            f"{error_terakhir}. Periksa SEPOLIA_RPC_URL pada "
            "secrets/env (atau jalankan Hardhat Node untuk mode lokal)."
        )

    # artifacts Hardhat berbentuk objek {"abi": [...]}, sedangkan
    # contracts/Contract.json berisi array ABI langsung.
    abi = (
        data_artifact
        if isinstance(data_artifact, list)
        else data_artifact["abi"]
    )

    kontrak = w3.eth.contract(
        address=contract_address,
        abi=abi
    )

    return w3, kontrak


class _RiwayatDipangkas(Exception):
    """Node tidak menyimpan blok lama (pruned history)."""


class _ProviderSempit(Exception):
    """Batas rentang provider terlalu kecil untuk riwayat panjang."""


def _riwayat_dipangkas(error):
    pesan = str(error).lower()

    return "pruned" in pesan or "4444" in pesan


def _kumpulkan_log(event_donasi, blok_akhir, ukuran_chunk):
    """Baca event per rentang blok, sesuai batas yang diterima provider."""

    mulai = DEPLOY_BLOCK

    if mulai > blok_akhir:
        return []

    # Permintaan pertama sekaligus mencari rentang terbesar yang diterima
    # provider. Bila ditolak, rentang diperkecil sampai berhasil.
    while True:
        selesai = min(mulai + ukuran_chunk - 1, blok_akhir)

        try:
            hasil = list(
                event_donasi.get_logs(
                    from_block=mulai,
                    to_block=selesai
                )
            )
            break
        except Exception as error:
            if _riwayat_dipangkas(error) or ukuran_chunk <= _CHUNK_MIN:
                raise
            ukuran_chunk = max(_CHUNK_MIN, ukuran_chunk // 2)

    sisa_blok = blok_akhir - selesai

    # Provider dengan batas rentang sangat kecil (mis. Alchemy free tier:
    # 10 blok) akan butuh ribuan permintaan untuk riwayat panjang, jadi
    # lebih baik pindah ke provider lain.
    if ukuran_chunk < _CHUNK_MIN_SEJARAH and sisa_blok > _SEJARAH_PANJANG:
        raise _ProviderSempit(
            f"rentang maksimal {ukuran_chunk} blok"
        )

    mulai = selesai + 1

    while mulai <= blok_akhir:
        selesai = min(mulai + ukuran_chunk - 1, blok_akhir)

        hasil.extend(
            event_donasi.get_logs(
                from_block=mulai,
                to_block=selesai
            )
        )

        mulai = selesai + 1

    return hasil


# RPC yang sudah terbukti gagal dan RPC yang terakhir berhasil. Disimpan
# selama proses berjalan agar percobaan berikutnya tidak mengulang
# provider yang sama.
_provider_log_gagal = set()
_provider_log_aktif = None
_w3_log_cache = {}


def _web3_log(url):
    if url not in _w3_log_cache:
        _w3_log_cache[url] = Web3(
            Web3.HTTPProvider(url, request_kwargs={"timeout": 30})
        )

    return _w3_log_cache[url]


def _kandidat_log_rpc():
    kandidat = []

    for url in (LOG_RPC_URL, RPC_URL, *_LOG_RPC_PUBLIK.get(CHAIN_ID, ())):
        if not url or url in kandidat:
            continue

        # Alchemy free tier membatasi eth_getLogs ke 10 blok, sehingga
        # tidak dipakai sebagai sumber riwayat kecuali memang diisi
        # sendiri lewat LOG_RPC_URL (mis. paket berbayar).
        if url == RPC_URL and "alchemy.com" in url.lower():
            continue

        kandidat.append(url)

    return kandidat


def _sensor_pesan(pesan):
    """Sembunyikan API key pada pesan error."""

    pesan = str(pesan)

    for url in _kandidat_log_rpc():
        if url and "/v2/" in url:
            pesan = pesan.replace(url, _nama_rpc(url))

    return pesan


def _ambil_log_blockscout(kontrak):
    """Riwayat DonationCreated lewat API Blockscout (tanpa API key)."""

    if not BLOCKSCOUT_API:
        raise RuntimeError("Blockscout tidak dikonfigurasi.")

    event_donasi = kontrak.events.DonationCreated()
    topik = (
        event_donasi.topic
        if isinstance(event_donasi.topic, str)
        else event_donasi.topic.hex()
    )

    respons = requests.get(
        BLOCKSCOUT_API,
        params={
            "module": "logs",
            "action": "getLogs",
            "fromBlock": DEPLOY_BLOCK,
            "toBlock": "latest",
            "address": kontrak.address,
            "topic0": topik,
        },
        timeout=30,
    )
    data = respons.json()

    if data.get("status") not in (1, "1") or not isinstance(
        data.get("result"), list
    ):
        raise RuntimeError(
            "Blockscout menolak permintaan riwayat event: "
            + str(data.get("message") or data)[:200]
        )

    hasil = []

    for item in data["result"]:
        log_mentah = {
            "address": Web3.to_checksum_address(item["address"]),
            "topics": [
                HexBytes(topik_log)
                for topik_log in item.get("topics", [])
                if topik_log
            ],
            "data": HexBytes(item.get("data", "0x")),
            "blockNumber": int(item["blockNumber"], 16),
            "transactionHash": HexBytes(item["transactionHash"]),
            "transactionIndex": int(item.get("transactionIndex", "0x0"), 16),
            "blockHash": HexBytes(item.get("blockHash") or ("0x" + "00" * 32)),
            "logIndex": int(item.get("logIndex", "0x0"), 16),
            "removed": False,
        }

        hasil.append(event_donasi.process_log(log_mentah))

    hasil.sort(key=lambda log: int(log["blockNumber"]))

    return hasil


def ambil_log_donasi(w3, kontrak, ukuran_chunk=None):
    """Membaca event DonationCreated dari sumber riwayat yang tersedia.

    Pembacaan dicoba berurutan lewat RPC utama, LOG_RPC_URL, dan RPC
    publik lain. Bila semuanya menolak eth_getLogs (mis. node pruned),
    riwayat dibaca lewat API Blockscout agar nomor blok dan hash
    transaksi tetap tampil.
    """

    global _provider_log_aktif

    if ukuran_chunk is None:
        ukuran_chunk = LOG_CHUNK_SIZE

    kepala = w3.eth.block_number

    urutan = []

    if _provider_log_aktif:
        urutan.append(_provider_log_aktif)

    for url in _kandidat_log_rpc():
        if url not in urutan:
            urutan.append(url)

    masalah = []

    for url in urutan:
        if url in _provider_log_gagal:
            continue

        try:
            w3_log = _web3_log(url)
            kontrak_log = w3_log.eth.contract(
                address=kontrak.address,
                abi=kontrak.abi
            )
            hasil = _kumpulkan_log(
                kontrak_log.events.DonationCreated(),
                kepala,
                ukuran_chunk
            )
        except Exception as error:
            _provider_log_gagal.add(url)
            masalah.append(
                f"{_nama_rpc(url)}: {_sensor_pesan(error)}"
            )
            continue

        _provider_log_aktif = url

        return hasil

    try:
        return _ambil_log_blockscout(kontrak)
    except Exception as error:
        masalah.append(f"Blockscout: {error}")

    raise ConnectionError(
        "Riwayat event tidak dapat dibaca. " + " | ".join(masalah)
    )


def ambil_id_donasi(kontrak, batas=1000):
    """Mencari ID donasi tanpa membaca event (fallback).

    Dipakai bila RPC tidak menyediakan riwayat event (mis. node pruned).
    Token ID dibuat berurutan mulai dari 1, jadi ID dicari berurutan
    sampai getDonation melempar error (donasi tidak ditemukan).
    """

    hasil = []

    for donation_id in range(1, batas + 1):
        try:
            data = kontrak.functions.getDonation(donation_id).call()
        except Exception:
            break

        if int(data[0]) == 0:
            break

        hasil.append(int(data[0]))

    return hasil


def ambil_donasi(donation_id):
    """Mengambil satu data donasi berdasarkan ID."""

    w3, kontrak = hubungkan_blockchain()

    data = kontrak.functions.getDonation(int(donation_id)).call()

    return {
        "id": data[0],
        "campaign_id": data[1],
        "nama_donatur": data[2],
        "alamat_donatur": data[3],
        "jumlah": data[4],
        "tujuan": data[5],
        "status": data[6],
        "timestamp": data[7],
    }


if __name__ == "__main__":
    try:
        w3, kontrak = hubungkan_blockchain()

        print("Koneksi blockchain berhasil!")
        print("Jaringan:", NAMA_JARINGAN)
        print("Chain ID:", w3.eth.chain_id)
        print("Alamat kontrak:", kontrak.address)
        print("Alamat pengelola:", kontrak.functions.pengelola().call())
        print("Deploy block:", DEPLOY_BLOCK)

    except Exception as error:
        print("Terjadi kesalahan:", error)
