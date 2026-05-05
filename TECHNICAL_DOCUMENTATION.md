# Dokumentasi Teknis: SMART LOCKER API

## 1. Gambaran Umum
SMART LOCKER API adalah sistem perangkat keras dan perangkat lunak lengkap yang dirancang untuk mengontrol lampu loker dan relay melalui komunikasi serial. Backend ini dibangun menggunakan FastAPI (`API_LOCKER.py`), yang berkomunikasi dengan mikrokontroler Arduino (`LAMP_SERIAL.ino`) melalui USB serial pada baud rate 115200.

---

## 2. Server API (`API_LOCKER.py`)
`API_LOCKER.py` adalah server FastAPI utama yang menjembatani panggilan REST API ke mikrokontroler.

**Fitur Utama:**
- **Auto-Discovery (Pencarian Otomatis):** Mendeteksi port COM Arduino secara otomatis dengan mencari Vendor ID (`0x1A86`) dan Product ID (`0x7523`), yang umumnya digunakan oleh chip serial CH340.
- **Robust Serial Handler (Penanganan Serial yang Tangguh):** Secara otomatis melakukan koneksi ulang jika koneksi fisik terputus.
- **Protokol Perintah:** Mengirimkan perintah berupa string teks biasa, misalnya `A1,B0\n` (Locker A NYALA, B MATI) atau `ALL1\n` / `ALL0\n` (Kontrol secara keseluruhan/semua loker).

*(Untuk detail lengkap mengenai endpoint REST API, silakan merujuk pada `API_DOCUMENTATION.md`)*

---

## 3. Instalasi (`install.bat`)
Proyek ini menyertakan skrip batch (`install.bat`) untuk mengotomatisasi instalasi paket Python. Skrip ini menggunakan file `.whl` lokal untuk instalasi secara offline.

**Cara Pemasangan (Instalasi):**

1. Pastikan Python sudah terinstal dan ditambahkan ke PATH sistem Anda.
2. Klik ganda `install.bat` atau jalankan melalui command line:

    ```cmd
    .\install.bat
    ```

3. **Apa yang dilakukan skrip ini:**
    - Membuat virtual environment dengan nama `venv`.
    - Mengaktifkan virtual environment tersebut.
    - Melakukan pembaruan (upgrade) pada `pip`.
    - Menginstal paket secara lokal dari direktori `wheels` tanpa memerlukan akses internet (`--no-index --find-links=wheels`).

4. Tunggu hingga prompt menampilkan: `Setup complete. Virtual environment "venv" is ready.`

---

## 4. Konfigurasi Perangkat Keras & Skematik
Perangkat keras terdiri dari Arduino yang terhubung ke modul relay.

### Skematik Elektrikal
![Skematik Elektrikal](./schematic_electrical.jpeg)

### Detail Spesifikasi & Pengkabelan (Wiring)
Berdasarkan skematik, berikut adalah detail teknis perangkat keras yang digunakan:
- **Mikrokontroler:** Arduino Mega ADK (Rev3) bertindak sebagai otak utama untuk memproses perintah API dan mengirimkan sinyal ke relay.
- **Relay Module:** Menggunakan Modul Relay 16-Channel (Sainsmart). Relay ini berfungsi sebagai sakelar elektronik untuk mengontrol daya pada lampu tower/buzzer.
- **Tower Light/Buzzer:** Menggunakan SHEMCO NPT5-1-K. Unit ini memiliki pin `COM`, `STEADY` (lampu menyala konstan), dan `FLICKER` (lampu berkedip). Dalam sistem ini, relay terhubung untuk memicu pin `STEADY`.
- **Power Supply (Sumber Daya Utama):** Terdapat Power Supply Utama (S-350-60) yang menyuplai tegangan DC.
  - Arus Positif (`V+`, `24V` DC) dari Power Supply terhubung paralel ke terminal **STEADY** pada setiap lampu tower.
  - Arus Negatif (`V-`, `24V` DC Ground) terhubung langsung ke terminal **COM** pada masing-masing channel relay.
- **Step-Down Converter:** Modul LM2596 Step-Down Power Supply digunakan untuk menurunkan tegangan dari Power Supply Utama menjadi tegangan operasi yang aman (misal 7V - 12V). Keluaran ini (`OUT+` dan `OUT-`) dihubungkan untuk menghidupkan Arduino (`VIN`/`7V - 12V` & `GND`) serta memberi daya logika pada Modul Relay (`5V` & `GND`).


### Konfigurasi Pin (Berdasarkan Skematik)
Skematik menunjukkan **Arduino Mega ADK** yang terhubung ke Modul Relay 16-Channel. Sambungan kabel dimulai dari pin digital Arduino **D49 turun hingga D40**. Untuk menyesuaikan pengaturan perangkat keras ini, konfigurasi `LAMP_SERIAL.ino` Anda harus diperbarui menjadi:

| Tower / Relay | ID Loker | Pin Arduino | Status Awal |
|:---:|:---:|:---:|:---:|
| TWR 1 / IN1 | **A** | 49 | OFF (LOW) |
| TWR 2 / IN2 | **B** | 48 | OFF (LOW) |
| TWR 3 / IN3 | **C** | 47 | OFF (LOW) |
| TWR 4 / IN4 | **D** | 46 | OFF (LOW) |
| TWR 5 / IN5 | **E** | 45 | OFF (LOW) |
| TWR 6 / IN6 | **F** | 44 | OFF (LOW) |
| TWR 7 / IN7 | **G** | 43 | OFF (LOW) |
| TWR 8 / IN8 | **H** | 42 | OFF (LOW) |
| TWR 9 / IN9 | **I** | 41 | OFF (LOW) |
| TWR 10 / IN10 | **J** | 40 | OFF (LOW) |

*(Catatan: Anda perlu memperbarui array `lockers` di `LAMP_SERIAL.ino`)*

---

## 5. Cara Menambahkan Lebih Banyak Relay
Sistem ini dirancang untuk dapat ditingkatkan hingga 26 loker (A-Z) dengan mudah. Jika Anda ingin menambahkan lebih banyak relay, Anda **hanya** perlu memperbarui kode Arduino. Backend FastAPI secara otomatis mendukung loker A-Z tanpa perlu modifikasi.

**Langkah-Langkah:**

1. Hubungkan relay baru ke pin digital yang tersedia di Arduino.
2. Buka `LAMP_SERIAL/LAMP_SERIAL.ino` di Arduino IDE.
3. Temukan definisi array `lockers`:

    ```cpp
    Locker lockers[] = {
      { 'A', 49, false },
      { 'B', 48, false }
    };
    ```

4. Tambahkan loker baru ke dalam daftar dengan tanda koma:

    ```cpp
    Locker lockers[] = {
      { 'A', 49, false },
      { 'B', 48, false },
      { 'C', 47, false },
      { 'D', 46, false },
      { 'E', 45, false },
      { 'F', 44, false },
      { 'G', 43, false },
      { 'H', 42, false },
      { 'I', 41, false },
      { 'J', 40, false }
    };
    ```

5. Lakukan kompilasi (compile) dan unggah (upload) kode `LAMP_SERIAL.ino` yang telah dimodifikasi ke Arduino Anda.
6. Relay baru siap digunakan! Anda dapat langsung mengirimkan permintaan API untuk menyalakannya (misal, POST `/towerlight` dengan loker `C` dan status `1`).

---

## 6. Panduan Debugging Langkah-demi-Langkah

### Skenario A: Relay tidak berbunyi "klik" (Masalah Hardware / Tingkat Arduino)
1. Biarkan Arduino tetap terhubung ke PC, tetapi **hentikan server Python FastAPI**.
2. Buka **Arduino IDE** lalu buka **Serial Monitor**.
3. Atur baud rate di pojok kanan bawah menjadi **115200**.
4. Ketik `A1` pada kotak input lalu tekan Enter.
5. **Output yang Diharapkan:** Anda seharusnya mendengar suara relay berbunyi klik, dan serial monitor akan membalas dengan:

    ```text
    Received: A1
    Locker A -> ON
    ```
   *Jika Anda tidak melihat respon ini, periksa kembali port COM, baud rate, atau unggah ulang (re-upload) kode Arduino.*

### Skenario B: API gagal mengirim perintah (Tingkat Python)
1. Jalankan server Python: `python API_LOCKER.py`.
2. Periksa output konsol (terminal) saat server mulai berjalan. Jika Anda melihat:

    `Serial not connected, attempting reconnect...`
    - Periksa koneksi kabel USB Anda.
    - Pastikan Arduino terdeteksi di Windows Device Manager di bawah bagian "Ports (COM & LPT)".
    - Periksa apakah ada aplikasi lain (seperti Arduino IDE Serial Monitor) yang sedang menggunakan port COM tersebut. **Hanya satu aplikasi yang dapat menggunakan port COM dalam satu waktu.**
3. Lakukan pengujian permintaan API melalui Swagger UI (`http://localhost:8000/docs`).
4. Perhatikan konsol Python. Anda seharusnya melihat:
   `Sent: A1`
   *Jika Anda melihat "Write failed", kemungkinan kabel serial longgar atau terputus.*

### Skenario C: Skrip Instalasi (`install.bat`) Gagal
1. Jika jendela terminal langsung tertutup, buka jendela `cmd` terlebih dahulu, arahkan (navigate) ke folder proyek, dan jalankan `install.bat` secara manual untuk melihat pesan error.
2. Jika muncul pesan `python is not recognized`, instal ulang Python dan pastikan Anda mencentang opsi **"Add Python to PATH"** selama proses instalasi.
3. Jika proses `pip install` gagal, pastikan direktori `wheels/` tersedia dan berisi file `.whl` yang tepat untuk paket-paket yang tercantum dalam `requirements.txt`.

### Skenario D: Troubleshooting Penambahan Relay Baru
1. **Loker Baru Tidak Merespon:** Jika Anda telah menambahkan relay baru (misalnya Loker `K`) namun tidak menyala saat API dipanggil, pastikan Anda telah menambahkan konfigurasi pin yang benar pada array `lockers` di dalam `LAMP_SERIAL.ino` lalu mengunggah (*upload*) ulang kode tersebut ke Arduino.
2. **Relay yang Salah Menyala:** Jika Anda memanggil `K1` namun relay lain yang menyala, periksa kembali pemetaan pin di `LAMP_SERIAL.ino`. Pastikan tidak ada pin Arduino yang digunakan secara ganda/duplikat dalam array `lockers`.
3. **Logika Relay Terbalik (Active Low vs Active High):** Kode `LAMP_SERIAL.ino` diatur untuk mengirimkan sinyal `HIGH` saat perintah `ON` diterima. Jika relay Anda justru mati saat `ON` dan menyala saat `OFF` (Active Low), ubah logika pada fungsi `setLocker` di `LAMP_SERIAL.ino` dari `digitalWrite(locker.relayPin, state ? HIGH : LOW);` menjadi `digitalWrite(locker.relayPin, state ? LOW : HIGH);`.
4. **Format API:** Pastikan nama loker yang Anda kirimkan lewat payload API adalah huruf kapital tunggal dari `A` hingga `Z`.
