import json
import os
from pathlib import Path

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
# eth_getLogs hanya 10 blok per permintaan, sehingga riwayat event tidak
# bisa dibaca dengan RPC tersebut. Bila RPC utama gagal, pembacaan event
# diulang memakai RPC publik yang masih menyimpan riwayat blok terbaru.
_LOG_RPC_DEFAULT = (
    "https://ethereum-sepolia-rpc.publicnode.com"
    if CHAIN_ID == 11155111
    else None
)
LOG_RPC_URL = _secret("LOG_RPC_URL", None) or _LOG_RPC_DEFAULT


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


def _kumpulkan_log(
    event_donasi,
    blok_akhir,
    ukuran_chunk,
    mulai=None,
    hasil=None
):
    """Baca event per rentang blok, perkecil rentang bila ditolak RPC."""

    if mulai is None:
        mulai = DEPLOY_BLOCK

    hasil = list(hasil) if hasil else []

    while mulai <= blok_akhir:
        selesai = min(mulai + ukuran_chunk - 1, blok_akhir)

        try:
            hasil.extend(
                event_donasi.get_logs(
                    from_block=mulai,
                    to_block=selesai
                )
            )
        except Exception:
            if ukuran_chunk <= 100:
                raise
            ukuran_chunk = max(100, ukuran_chunk // 2)
            continue

        mulai = selesai + 1

    return hasil


# Ditandai True bila RPC utama terbukti tidak mendukung eth_getLogs
# (mis. Alchemy free tier: maksimal 10 blok per permintaan), agar
# percobaan berikutnya langsung memakai LOG_RPC_URL.
_log_rpc_utama_gagal = False
_w3_log_cache = None


def _provider_log():
    """Web3 untuk pembacaan event (LOG_RPC_URL)."""

    global _w3_log_cache

    if _w3_log_cache is None:
        _w3_log_cache = Web3(
            Web3.HTTPProvider(LOG_RPC_URL, request_kwargs={"timeout": 30})
        )

    return _w3_log_cache


def ambil_log_donasi(w3, kontrak, ukuran_chunk=None):
    """Membaca event DonationCreated secara bertahap per rentang blok.

    RPC publik seperti Alchemy/PublicNode membatasi jumlah blok per
    eth_getLogs. Pembacaan dari blok 0 sampai latest bisa ditolak, jadi
    event dibaca per chunk mulai dari DEPLOY_BLOCK. Jika provider menolak
    rentang tertentu, ukuran chunk diperkecil otomatis. Bila RPC utama
    tetap menolak (mis. Alchemy free tier hanya 10 blok), pembacaan
    dilanjutkan memakai LOG_RPC_URL dan percobaan berikutnya langsung
    memakai RPC tersebut.
    """

    global _log_rpc_utama_gagal

    if ukuran_chunk is None:
        ukuran_chunk = LOG_CHUNK_SIZE

    event_donasi = kontrak.events.DonationCreated()

    if not _log_rpc_utama_gagal:

        try:
            kepala = w3.eth.block_number
            mulai = DEPLOY_BLOCK
            hasil = []

            # Satu permintaan pertama sekaligus menjadi uji batas
            # provider, sehingga tidak ada rentang yang dibaca dua kali.
            if mulai <= kepala:
                selesai = min(mulai + ukuran_chunk - 1, kepala)
                hasil = list(
                    event_donasi.get_logs(
                        from_block=mulai,
                        to_block=selesai
                    )
                )
                mulai = selesai + 1

            return _kumpulkan_log(
                event_donasi,
                kepala,
                ukuran_chunk,
                mulai=mulai,
                hasil=hasil
            )

        except Exception:
            if not LOG_RPC_URL or LOG_RPC_URL == RPC_URL:
                # Tanpa RPC cadangan: ulangi dengan penyusutan otomatis.
                return _kumpulkan_log(
                    event_donasi,
                    w3.eth.block_number,
                    LOG_CHUNK_SIZE
                )

            _log_rpc_utama_gagal = True

    w3_log = _provider_log()
    kontrak_log = w3_log.eth.contract(
        address=kontrak.address,
        abi=kontrak.abi
    )

    return _kumpulkan_log(
        kontrak_log.events.DonationCreated(),
        w3_log.eth.block_number,
        ukuran_chunk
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
