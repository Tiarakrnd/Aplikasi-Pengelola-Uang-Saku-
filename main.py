import json
import os
from datetime import datetime

DATA_FILE = "data_keuangan.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"saldo": 0, "transactions": []}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "saldo" not in data or "transactions" not in data:
            return {"saldo": 0, "transactions": []}
        return data
    except (json.JSONDecodeError, ValueError):
        print("Peringatan: file data rusak. Membuat data baru.")
        try:
            os.rename(DATA_FILE, DATA_FILE + ".bak")
        except Exception:
            pass
        return {"saldo": 0, "transactions": []}
    except Exception as e:
        print(f"Error saat memuat data: {e}")
        return {"saldo": 0, "transactions": []}


def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Gagal menyimpan data: {e}")


data = load_data()


def format_rupiah(amount):
    sign = "-" if amount < 0 else ""
    amt = abs(round(amount, 2))
    integer = int(amt)
    frac = int(round((amt - integer) * 100))
    int_str = f"{integer:,}".replace(",", ".")
    if frac:
        return f"{sign}Rp {int_str},{frac:02d}"
    return f"{sign}Rp {int_str}"


COLOR_PINK = "\033[95m"
BG_PINK = "\033[48;5;213m"
RESET = "\033[0m"


def print_table(headers, rows, max_widths=None):
    # determine column widths
    cols = len(headers)
    col_widths = [len(h) for h in headers]
    for r in rows:
        for i in range(cols):
            col_widths[i] = max(col_widths[i], len(str(r[i])))
    if max_widths:
        for i in range(min(len(max_widths), cols)):
            if max_widths[i] and col_widths[i] > max_widths[i]:
                col_widths[i] = max_widths[i]

    # box-drawing characters for solid borders
    H = "─"
    V = "│"
    TL = "┌"
    TR = "┐"
    BL = "└"
    BR = "┘"
    TM = "┬"
    BM = "┴"
    LM = "├"
    RM = "┤"
    CM = "┼"

    # build separators without color codes
    top = TL + TM.join([H * (w + 2) for w in col_widths]) + TR
    mid = LM + CM.join([H * (w + 2) for w in col_widths]) + RM
    bottom = BL + BM.join([H * (w + 2) for w in col_widths]) + BR

    # print top border (colored)
    print(COLOR_PINK + top + RESET)
    
    # print header with pink background
    header_cells = []
    for i in range(cols):
        header_cells.append(f" {headers[i]:{col_widths[i]}} ")
    header_row = V + V.join(header_cells) + V
    print(COLOR_PINK + BG_PINK + header_row + RESET)
    
    # print middle separator (colored)
    print(COLOR_PINK + mid + RESET)

    # print rows (colored borders only)
    for r in rows:
        cells = []
        for i in range(cols):
            text = str(r[i])
            if max_widths and i < len(max_widths) and max_widths[i] and len(text) > max_widths[i]:
                text = text[: max_widths[i] - 3] + "..."
            cells.append(f" {text:{col_widths[i]}} ")
        row_str = V + V.join(cells) + V
        print(COLOR_PINK + row_str + RESET)
    
    # print bottom border (colored)
    print(COLOR_PINK + bottom + RESET)


def tambah_pemasukan():
    try:
        jumlah = input("Masukkan jumlah pemasukan: ")
        jumlah = float(jumlah)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0")
            return
    except ValueError:
        print("Nilai tidak valid")
        return

    deskripsi = input("Deskripsi (opsional): ")
    data["saldo"] += jumlah
    data["transactions"].append({
        "type": "pemasukan",
        "amount": jumlah,
        "description": deskripsi,
        "timestamp": datetime.now().isoformat()
    })
    save_data(data)
    
    # Display success in table
    headers = ["✅ Status", "💰 Nominal", "📝 Deskripsi"]
    rows = [["Berhasil Ditambahkan", format_rupiah(jumlah), deskripsi]]
    print_table(headers, rows, max_widths=[20, 20, 40])


def tambah_pengeluaran():
    try:
        jumlah = input("Masukkan jumlah pengeluaran: ")
        jumlah = float(jumlah)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0")
            return
    except ValueError:
        print("Nilai tidak valid")
        return

    deskripsi = input("Deskripsi pengeluaran: ")
    if jumlah > data["saldo"]:
        print("Saldo tidak cukup. Transaksi dibatalkan.")
        return

    data["saldo"] -= jumlah
    data["transactions"].append({
        "type": "pengeluaran",
        "amount": jumlah,
        "description": deskripsi,
        "timestamp": datetime.now().isoformat()
    })
    save_data(data)
    
    # Display success in table
    headers = ["✅ Status", "👜 Nominal", "📝 Deskripsi"]
    rows = [["Berhasil Dikurangi", format_rupiah(jumlah), deskripsi]]
    print_table(headers, rows, max_widths=[20, 20, 40])


def lihat_saldo():
    saldo = data.get("saldo", 0)
    print("=== Saldo Saat Ini ===")
    print(f"Total saldo: {format_rupiah(saldo)}")
    lihat = input("Lihat riwayat transaksi? (y/n): ")
    if lihat.lower() == "y":
        txs = data.get("transactions", [])
        if not txs:
            print("Belum ada transaksi")
            return
        headers = ["✨ No", "🕒 Tanggal & Jam", "📌 Tipe", "📝 Deskripsi", "💰 Jumlah"]
        rows = []
        for i, tx in enumerate(reversed(txs), 1):
            ttype = tx.get("type")
            amt = tx.get("amount")
            desc = tx.get("description", "")
            ts = tx.get("timestamp", "")
            # format timestamp: "2026-02-03T10:30:45.123456" -> "03/02/2026 10:30"
            if ts:
                dt = datetime.fromisoformat(ts)
                ts = dt.strftime("%d/%m/%Y %H:%M")
            rows.append([i, ts, ttype, desc, format_rupiah(amt)])
        print("--- Riwayat Transaksi ---")
        print_table(headers, rows, max_widths=[4, 19, 12, 40, 20])


def laporan():
    pemasukan_total = 0
    pengeluaran_total = 0
    for tx in data.get("transactions", []):
        if tx.get("type") == "pemasukan":
            pemasukan_total += tx.get("amount", 0)
        elif tx.get("type") == "pengeluaran":
            pengeluaran_total += tx.get("amount", 0)

    print("=== Laporan Rekap ===")
    rows = [
        ["💗 Pemasukan", format_rupiah(pemasukan_total)],
        ["💔 Pengeluaran", format_rupiah(pengeluaran_total)],
        ["🎀 Saldo", format_rupiah(data.get("saldo", 0))],
    ]
    print_table(["📊 Jenis", "💸 Jumlah"], rows, max_widths=[20, 20])


def menu():
    print("=== Aplikasi Pengelola Uang Saku ===")
    print("1. Tambah pemasukan")
    print("2. Tambah pengeluaran")
    print("3. Lihat saldo & riwayat")
    print("4. Laporan rekap")
    print("5. Keluar")


if __name__ == "__main__":
    while True:
        menu()
        pilihan = input("Pilih menu: ")

        if pilihan == "1":
            tambah_pemasukan()
        elif pilihan == "2":
            tambah_pengeluaran()
        elif pilihan == "3":
            lihat_saldo()
        elif pilihan == "4":
            laporan()
        elif pilihan == "5":
            print("Terima kasih!")
            break
        else:
            print("Pilihan tidak valid")