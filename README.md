# 🤝 AmalTransparan

**Transparansi donasi, membangun kepercayaan.**

- **Aplikasi online:** https://amaltransparanfinal.streamlit.app
- **Smart contract (Sepolia):** [`0x9740Eef1148078D1839a08673661317882bB0b4f`](https://sepolia.etherscan.io/address/0x9740Eef1148078D1839a08673661317882bB0b4f)

## Tentang proyek

Sering kali orang ragu berdonasi karena tidak tahu ke mana uangnya pergi. Setelah donasi diberikan, donatur jarang mendapat kabar apakah dana benar-benar sampai kepada yang membutuhkan. AmalTransparan dibuat untuk menjawab masalah itu.

AmalTransparan adalah aplikasi web pencatat donasi yang memanfaatkan teknologi blockchain. Setiap langkah perjalanan sebuah donasi, mulai dari dicatat, dikelola, disalurkan, sampai diverifikasi, disimpan di smart contract. Data di blockchain tidak bisa diubah diam-diam, sehingga siapa pun dapat memeriksa riwayat donasi kapan saja tanpa harus percaya begitu saja kepada pengelola.

Proyek ini dikembangkan sebagai tugas mata kuliah Blockchain. Aplikasi dapat dijalankan di jaringan lokal Hardhat untuk pengembangan, lalu di-deploy ke testnet **Sepolia** dan dihosting di **Streamlit Community Cloud** untuk demonstrasi online. Karena memakai testnet, proyek ini tidak untuk menampung dana sungguhan.

## Bagaimana cara kerjanya

Sebuah donasi melewati empat tahap.

Pertama, **donatur mencatat donasi**. Ia mengisi ID kampanye, namanya, dan nominal donasi, lalu mengonfirmasi transaksi lewat MetaMask. Pada tahap ini smart contract menyimpan data donasi dan menerbitkan NFT sebagai bukti pencatatan.

Kedua, **pengelola mengelola donasi**. Pengelola menuliskan tujuan penggunaan dana, misalnya pembelian sembako untuk korban bencana, sehingga arah penggunaan dana tercatat secara terbuka.

Ketiga, **pengelola menyalurkan bantuan**. Pengelola mencatat siapa penerima bantuan dan berapa jumlahnya. Jumlah yang disalurkan tidak boleh melebihi saldo kampanye.

Keempat, **pengawas memverifikasi**. Pengawas adalah pihak terpisah dari pengelola. Ia memeriksa dan memverifikasi donasi yang sudah disalurkan, sehingga ada pihak independen yang ikut menjaga kejujuran proses.

Status setiap donasi dapat dilihat kapan saja, dari "Menunggu diproses" sampai "Terverifikasi".

## Siapa saja yang terlibat

Aplikasi mengenali tiga peran berdasarkan alamat wallet yang terhubung.

**Pengelola** adalah akun yang melakukan deploy smart contract. Pengelola berhak mengelola donasi, menyalurkan bantuan, dan mendaftarkan pengawas.

**Pengawas** adalah alamat yang didaftarkan oleh pengelola. Tugasnya hanya satu, yaitu memverifikasi donasi yang sudah disalurkan.

**Donatur atau pengguna umum** adalah siapa saja selain keduanya. Mereka dapat mencatat donasi dan melihat seluruh data yang ada, karena semua informasi bersifat terbuka.

## Apa yang bisa dilakukan di aplikasi

Aplikasi terdiri dari beberapa halaman yang dipilih lewat menu di bagian atas.

**Beranda** memberi gambaran cepat tentang kondisi platform: total donasi yang tercatat, jumlah kampanye, dan jumlah donasi yang sudah terverifikasi. Halaman ini juga menjelaskan perjalanan sebuah donasi, menampilkan grafik dana per kampanye, dan daftar aktivitas terbaru.

**Kampanye** adalah tempat untuk memantau setiap kampanye. Setiap kampanye tampil sebagai kartu yang berisi total dana, jumlah donasi dan donatur, serta bar yang menunjukkan berapa donasi yang masih menunggu, sedang dikelola, sudah disalurkan, atau sudah terverifikasi. Kampanye dapat dicari berdasarkan nama, disaring menurut tahapnya, dan diurutkan berdasarkan dana terbesar, yang terbaru, atau progres tertinggi. Dari kartu, pengguna dapat membuka halaman detail yang memuat saldo kampanye, posisi dana di tiap tahap, grafik perkembangan dana, daftar seluruh donasi yang dapat diunduh sebagai CSV, peringkat donatur, serta linimasa aktivitas lengkap dengan nomor blok dan hash transaksi. Dari halaman detail, pengguna juga bisa langsung berdonasi ke kampanye tersebut.

**Donasi, Kelola, Salurkan, dan Verifikasi** adalah empat halaman transaksi yang sesuai dengan tahapan di atas. Setiap halaman memeriksa lebih dulu apakah wallet sudah terhubung, apakah jaringannya benar, dan apakah akun yang dipakai memang berhak melakukan aksi tersebut.

**Pengawas** dipakai pengelola untuk mendaftarkan alamat wallet pengawas.

**Riwayat** menampilkan semua catatan donasi dalam satu tabel. Pengguna dapat mencari berdasarkan kampanye, nama donatur, alamat wallet, atau tujuan penggunaan, menyaring berdasarkan status, dan mengunduh hasilnya.

**Detail Donasi** menunjukkan data lengkap satu donasi, termasuk tahapan yang sudah dilalui, waktu pencatatan, nomor blok, dan hash transaksinya, sehingga setiap donasi bisa dilacak sampai ke blockchain.

**Wallet** dipakai untuk menghubungkan MetaMask. Setelah terhubung, halaman ini menampilkan alamat, saldo ETH, jaringan yang dipakai, dan peran akun beserta hak aksesnya.

**Info** menampilkan keterangan jaringan, jumlah blok, dan alamat smart contract yang digunakan.

## Teknologi yang dipakai

Antarmuka dibuat dengan **Streamlit** sehingga seluruh aplikasi ditulis dalam Python. Smart contract **Solidity** dikompilasi dan di-deploy memakai **Hardhat**, baik ke jaringan lokal maupun ke testnet **Sepolia**. Aplikasi membaca data kontrak lewat **web3.py** dan RPC Sepolia, transaksi ditandatangani pengguna melalui **MetaMask**, dan aplikasinya dihosting di **Streamlit Community Cloud**. Jembatan antara Streamlit dan MetaMask di browser memakai pustaka **streamlit-js-eval**.

## Penjelasan kode

Seluruh antarmuka ada dalam satu file, `app.py`, dan dibaca dari atas ke bawah. Streamlit menjalankan ulang file ini setiap kali pengguna menekan tombol atau mengganti menu, jadi urutan penulisannya penting. Bagian ini menjelaskan isi file tersebut supaya mudah dipelajari dan dikembangkan.

### Susunan `app.py`

File ini terbagi menjadi beberapa blok berurutan:

1. **Konfigurasi halaman dan CSS.** `st.set_page_config` mengatur judul tab, lalu satu blok CSS besar mengatur seluruh tampilan. Warna, radius sudut, dan warna status disimpan sebagai variabel di `:root` (misalnya `--brand` dan `--s0` sampai `--s3`) supaya mengganti tema cukup mengubah variabel itu.
2. **Fungsi bantu tampilan.** Fungsi kecil yang dipakai berulang di semua halaman, seperti `rupiah()` untuk format `Rp 1.500.000`, `waktu_fmt()` untuk tanggal, `pendek()` untuk menyingkat alamat wallet, `chip_status()` untuk label status berwarna, dan `bar_tahapan()` untuk bar progres bertumpuk.
3. **Bar merek dan navigasi.** Menu dibuat dari satu `st.radio` horizontal dengan key `menu_fitur`, lalu dipercantik lewat CSS menjadi tab.
4. **Integrasi MetaMask.** Menghubungkan wallet dan menyimpan hasilnya di `st.session_state`.
5. **Koneksi kontrak dan pembacaan data.** Mengambil semua donasi dari blockchain menjadi satu tabel `data_donasi`.
6. **Halaman-halaman.** Rangkaian `if / elif menu_pilihan == ...`, satu cabang untuk setiap menu.
7. **Footer.**

### Menghubungkan MetaMask dari Streamlit

Streamlit berjalan di server (Python), sedangkan MetaMask hidup di browser. Karena itu aplikasi memakai `streamlit_js_eval` untuk menjalankan JavaScript di browser dan mengambil hasilnya kembali ke Python. Pola dasarnya:

```python
javascript = """
(async () => {
    const provider = window.parent.ethereum || window.ethereum;
    const accounts = await provider.request({ method: "eth_requestAccounts" });
    ...
    return JSON.stringify({ account: accounts[0], chainId: ..., balanceEth: ... });
})()
"""

hasil = streamlit_js_eval(js_expressions=javascript, want_output=True, key="AMALTRANSPARAN_METAMASK")
```

Hasilnya berupa teks JSON yang diurai lalu disimpan di `st.session_state.wallet_data`, sehingga semua halaman bisa memakainya. Agar JavaScript hanya berjalan saat tombol ditekan, kode memakai penghitung `wallet_request_id`. Penghitung itu naik setiap tombol Hubungkan MetaMask diklik, dan JavaScript baru dikirim ketika nilainya lebih dari nol.

### Alur satu transaksi

Semua halaman transaksi (Donasi, Kelola, Salurkan, Verifikasi, Pengawas) memakai pola yang sama:

1. **Validasi** isian form, kondisi wallet, jaringan (`CHAIN_ID`: 11155111 untuk Sepolia, 31337 untuk Hardhat Local), dan hak akses akun.
2. **Menyiapkan calldata.** Python menyusun data pemanggilan fungsi kontrak, misalnya:

   ```python
   calldata = kontrak.functions.createDonation(
       campaign_id, nama_donatur, int(nominal_donasi), metadata_uri
   )._encode_transaction_data()
   ```

3. **Mengirim lewat MetaMask.** Calldata dimasukkan ke JavaScript yang memanggil `eth_sendTransaction`. Pengguna melihat jendela konfirmasi MetaMask dan menandatangani di sana.
4. **Menunggu konfirmasi.** Hash transaksi yang dikembalikan dipakai oleh `w3.eth.wait_for_transaction_receipt(...)`.
5. **Menampilkan hasil.** Bila `receipt.status == 1`, transaksi berhasil dan halaman menampilkan hash serta nomor blok. Beberapa halaman lalu memanggil `st.rerun()` agar data langsung ikut diperbarui.

Aplikasi tidak pernah menyimpan atau meminta private key. Penandatanganan seluruhnya terjadi di MetaMask.

### Membaca data dari blockchain

Daftar donasi dibangun dari event `DonationCreated` milik kontrak:

1. `ambil_log_donasi(w3, kontrak)` membaca event mulai dari `DEPLOY_BLOCK` (blok saat kontrak di-deploy) secara bertahap per chunk. Ini penting di Sepolia karena provider RPC membatasi jumlah blok per `eth_getLogs`. Bila semua RPC menolak (mis. node pruned atau batas 10 blok), nomor blok dan hash transaksi diambil dari API Blockscout.
2. ID donasi dikumpulkan dari `log["args"]["donationId"]`.
3. Untuk setiap ID, `kontrak.functions.getDonation(id).call()` membaca data lengkapnya.
4. Hasilnya dikumpulkan menjadi `pandas.DataFrame` bernama `data_donasi`, dengan kolom `ID`, `Kampanye`, `Donatur`, `Alamat Donatur`, `Jumlah`, `Tujuan`, `Status`, `Timestamp`, `Block`, dan `Tx Hash`.

Nomor blok dan hash transaksi diambil dari log event, bukan dari fungsi `getDonation`. Koneksi ke kontrak dibungkus `@st.cache_resource` supaya tidak dibuat ulang setiap halaman dimuat. Tombol **Segarkan Data** di halaman Info menghapus cache itu.

### Pengecekan hak akses

Hak akses dicek dengan membandingkan alamat wallet yang terhubung dengan alamat di kontrak, dalam huruf kecil agar tidak terpengaruh perbedaan huruf besar dan kecil:

```python
wallet_kelola["account"].lower() != alamat_pengelola.lower()
```

Alamat pengelola dibaca dari `kontrak.functions.pengelola().call()` dan alamat pengawas dari `kontrak.functions.pengawas().call()`. Pengecekan di aplikasi ini hanya untuk memberi pesan yang jelas kepada pengguna. Penjaga sebenarnya tetap smart contract, yang akan menolak transaksi dari akun yang tidak berhak.

### Pengolahan data kampanye

Halaman Kampanye mengelompokkan `data_donasi` berdasarkan nama kampanye dengan `groupby("Kampanye")`. Untuk setiap kampanye dihitung dana masuk, jumlah donasi, jumlah donatur unik (dari alamat wallet), jumlah donasi di tiap status, progres penyaluran, dan saldo dari `campaignBalance`. Tahap kampanye ditentukan sederhana: semua donasi terverifikasi berarti selesai, ada yang sudah disalurkan berarti sedang berjalan, selain itu berarti menunggu.

Perpindahan antara daftar dan detail kampanye memakai `st.session_state.kampanye_aktif`. Tombol kartu memanggil fungsi callback:

- `buka_kampanye(nama)` mengisi kampanye aktif sehingga halaman detail tampil.
- `tutup_kampanye()` mengosongkannya sehingga kembali ke daftar.
- `donasi_ke_kampanye(nama)` mengisi `prefill_kampanye` lalu memindahkan menu ke Donasi, sehingga ID kampanye di form sudah terisi.

Callback dipakai, bukan `if st.button(...)`, karena callback berjalan sebelum halaman digambar ulang. Dengan begitu perubahan menu dan kampanye langsung terlihat pada tampilan berikutnya.

### Tampilan dan keamanan teks

Elemen HTML kustom (kartu kampanye, chip status, hero, linimasa) dibuat lewat fungsi `h()`, yang menggabungkan HTML menjadi satu baris supaya tidak dibaca sebagai blok kode oleh markdown. Nama donatur dan nama kampanye berasal dari input pengguna, jadi selalu dilewatkan ke `html.escape()` sebelum dimasukkan ke HTML. Tanpa itu, seseorang bisa menyisipkan kode HTML lewat nama donatur.

### Menambah menu atau fitur baru

Untuk menambahkan satu halaman baru:

1. Tambahkan konstanta menu, misalnya `M_LAPORAN = "Laporan"`.
2. Masukkan konstanta itu ke daftar pilihan `st.radio` dengan urutan yang diinginkan.
3. Tambahkan cabang `elif menu_pilihan == M_LAPORAN:` di bagian halaman, sebelum blok `except`.
4. Bila halaman itu mengirim transaksi, tambahkan juga ke `MENU_TRANSAKSI` agar bar status wallet ikut tampil.

Untuk fitur yang butuh data baru dari kontrak, tambahkan fungsi di smart contract, perbarui ABI di `abi/AmalTransparan.json` (file ini ikut repository), lalu panggil lewat `kontrak.functions.namaFungsi(...)`.

### Hal yang perlu diperhatikan

- Kolom alamat di form **Pengawas** harus diisi dengan alamat wallet pengawas yang valid.
- File `blockchain_connector.py` mengembalikan dua nilai, objek `w3` dan objek `kontrak`. Alamat kontrak, Chain ID, dan blok deploy dibaca dari secrets/env atau `deployment.json`.
- File `abi/AmalTransparan.json` harus ikut di-commit karena folder `artifacts/` tidak ikut repository. File ini diperbarui otomatis oleh `scripts/deploy.js`.
- Kode memakai `use_container_width` dan `st.column_config.ProgressColumn`, yang membutuhkan Streamlit versi yang cukup baru.

## Cara menjalankan

Prasyarat: Python 3.10+, Node.js 20+, Git, browser Chrome dengan ekstensi MetaMask, serta akun GitHub. Untuk mode Sepolia, siapkan RPC URL (Alchemy atau provider lain), akun MetaMask dengan Sepolia ETH, dan API key Etherscan untuk verifikasi.

### 1. Pasang dependensi

```bash
pip install -r requirements.txt
npm install
```

### 2. Deploy smart contract ke Sepolia

Buat file `.env` di root proyek (jangan di-commit). Contoh tersedia di `.env.example`:

```bash
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA
DEPLOYER_PRIVATE_KEY=0xPRIVATE_KEY_AKUN_DEPLOYER
ETHERSCAN_API_KEY=API_KEY_ETHERSCAN
```

Compile, uji, lalu deploy:

```bash
npx hardhat compile
npx hardhat test
npx hardhat run scripts/deploy.js --network sepolia
```

Skrip deploy akan menulis `deployment.json` (alamat, chain ID, blok deploy) dan `abi/AmalTransparan.json`. Verifikasi kontrak di Sepolia Etherscan dengan:

```bash
npx hardhat verify --network sepolia <ALAMAT_KONTRAK>
```

Akun yang dipakai saat deploy otomatis menjadi **pengelola**.

### 3. Konfigurasi Streamlit

Buat `.streamlit/secrets.toml` (jangan di-commit) atau isi lewat menu Secrets di Streamlit Cloud:

```toml
SEPOLIA_RPC_URL = "https://eth-sepolia.g.alchemy.com/v2/API_KEY_ANDA"
CONTRACT_ADDRESS = "0x9740Eef1148078D1839a08673661317882bB0b4f"
CHAIN_ID = 11155111
DEPLOY_BLOCK = 12315774

# Opsional: RPC khusus pembacaan event (eth_getLogs).
# LOG_RPC_URL = "https://sepolia.gateway.tenderly.co"

# Opsional: API Blockscout untuk nomor blok & hash transaksi.
# BLOCKSCOUT_API = "https://eth-sepolia.blockscout.com/api"
```

`DEPLOY_BLOCK` boleh disalin dari `deployment.json`. Jika diisi `0`, nilai dari `deployment.json` yang dipakai.

Jika koneksi RPC utama gagal (key salah atau URL keliru), aplikasi otomatis mencoba `LOG_RPC_URL` lalu RPC publik cadangan, sehingga tetap bisa dibuka.

Pembacaan event mencoba beberapa sumber secara berurutan karena tiap provider punya batas sendiri:

1. `LOG_RPC_URL` bila diisi.
2. RPC utama, kecuali Alchemy (paket gratis membatasi `eth_getLogs` ke 10 blok per permintaan).
3. RPC publik Sepolia: Tenderly Gateway, lalu PublicNode. PublicNode bisa berupa node *pruned* (error `4444 pruned history unavailable`) dan otomatis dilewati.
4. API Blockscout, yang tidak membutuhkan API key. Sumber ini membuat nomor blok dan hash transaksi tetap tampil meski semua RPC menolak `eth_getLogs`.

Provider yang sudah gagal diingat selama proses berjalan, sehingga halaman berikutnya tidak mengulang percobaan yang sama. Bila seluruh sumber gagal, aplikasi memuat daftar donasi tanpa nomor blok/hash transaksi.

`deployment.json` sudah berisi alamat kontrak Sepolia hasil deploy terakhir. Tanpa secrets, aplikasi tetap dapat membaca kontrak lewat RPC publik cadangan, dan riwayat event dibaca lewat RPC publik yang sama.

Jalankan aplikasi secara lokal:

```bash
streamlit run app.py
```

### 4. Deploy ke Streamlit Community Cloud

1. Push repository ke GitHub. Pastikan `.env` dan `.streamlit/secrets.toml` tidak ikut ter-commit.
2. Buka https://share.streamlit.io, pilih **Create app**, lalu arahkan ke repository, branch, dan entry point `app.py`.
3. Isi Secrets dengan `SEPOLIA_RPC_URL`, `CONTRACT_ADDRESS`, `CHAIN_ID`, dan `DEPLOY_BLOCK`.
4. Klik **Deploy**, lalu uji seluruh fungsi dari URL online.

Aplikasi hasil deploy tersedia di https://amaltransparanfinal.streamlit.app (repo `nafissy07/AmalTransparanFinal`, branch `main`, entry point `app.py`).

### Mode lokal (opsional)

Untuk pengembangan tanpa Sepolia, jalankan node lokal lalu deploy:

```bash
npx hardhat node
# di terminal lain
npx hardhat run scripts/deploy.js --network localhost
```

Gunakan secrets/env `SEPOLIA_RPC_URL=http://127.0.0.1:8545` dan `CHAIN_ID=31337`. Data node lokal hilang saat node dimatikan.

## Menyiapkan MetaMask

Untuk Sepolia, pilih jaringan **Sepolia** di MetaMask (Chain ID `11155111`). Aplikasi juga menyediakan tombol **Pindah ke Sepolia** di halaman Wallet jika wallet masih berada di jaringan lain.

Gunakan akun yang melakukan deploy sebagai **pengelola**, satu akun lain sebagai **pengawas**, dan akun lainnya sebagai **donatur**. Setiap akun membutuhkan Sepolia ETH untuk membayar gas. Buka menu **Wallet** di aplikasi lalu klik **Hubungkan MetaMask**.

Private key akun Hardhat bersifat publik. Jangan pernah memakai akun testing tersebut untuk aset sungguhan.

## Contoh alur penggunaan

Mulailah sebagai pengelola dengan mendaftarkan alamat pengawas lewat menu **Pengawas**. Lalu, sebagai donatur, buka menu **Donasi** dan catat satu donasi untuk kampanye tertentu. Kembali sebagai pengelola, buka menu **Kelola** untuk menetapkan tujuan penggunaan dana, kemudian menu **Salurkan** untuk mencatat penyaluran kepada penerima. Berpindah ke akun pengawas, buka menu **Verifikasi** untuk memverifikasi penyaluran tersebut. Sepanjang proses, menu **Kampanye** dan **Detail Donasi** akan memperlihatkan perubahan status secara langsung.

## Batasan saat ini

Nominal donasi dicatat sebagai data di smart contract. Kontrak belum memindahkan ETH atau uang sungguhan, jadi angka tersebut bukan bukti transfer.

Kontrak juga belum menyimpan target dana untuk tiap kampanye. Karena itu progres kampanye dihitung dari seberapa banyak donasi yang sudah mencapai tahap penyaluran, bukan dari persentase terhadap target.

Aplikasi diuji pada testnet Sepolia dan Streamlit Community Cloud. Karena memakai testnet, kontrak dapat di-deploy ulang kapan saja; perbarui `deployment.json`, `abi/AmalTransparan.json`, dan Secrets setelah deploy ulang.

## Jika ada masalah

Bila aplikasi tidak dapat terhubung ke smart contract, periksa `SEPOLIA_RPC_URL`, `CONTRACT_ADDRESS`, dan `CHAIN_ID` di Secrets. Pesan error menyebutkan RPC mana yang gagal (API key disamarkan). Pastikan kontrak ada di jaringan tersebut dan `DEPLOY_BLOCK` sesuai hasil deploy. Bila riwayat event tidak terbaca, aplikasi sudah otomatis mencoba RPC lain dan Blockscout; isi `LOG_RPC_URL` atau `BLOCKSCOUT_API` bila ingin memakai sumber tertentu. Bila MetaMask tidak terdeteksi, buka aplikasi lewat browser dengan ekstensi MetaMask aktif. Bila transaksi gagal karena nonce, buka pengaturan lanjutan MetaMask dan hapus data aktivitas tab. Bila verifikasi Etherscan gagal karena bytecode tidak cocok, deploy ulang kontrak dengan source saat ini lalu jalankan verifikasi lagi.

## Lisensi

Proyek ini dibuat untuk keperluan pembelajaran. Tambahkan lisensi sesuai kebutuhan.