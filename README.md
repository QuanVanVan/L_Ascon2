# L_Ascon2

## Cấu trúc dự án

```
L_Ascon2/
├── README.md
├── aead_app/                                           Ứng dụng L_Ascon2
│   ├── L_Ascon2.bat                                    Mở giao diện
│   ├── main.py
│   │
│   ├── data/
│   │   ├── LWC_AEAD_KAT_128_128.txt                    Bộ test Ascon-AEAD128
│   │   └── LWC_AEAD_KAT_128_128_L_Ascon2.txt           Bộ test L_Ascon2
│   ├── ascon/                                          Phần mật mã
│   │   ├── xu_ly_bit.py                                rotr, rotl: xoay phải / trái từ 64 bit
│   │   ├── hoan_vi.py                                  Hoán vị Ascon-p
│   │   │
│   │   ├── ma_hoa.py                                   Ascon-AEAD128
│   │   │
│   │   ├── tep_kat.py                                  đọc tệp KAT, chọn tầng theo tên tệp
│   │   ├── kich_ban.py                                 Kịch bản kiểm thử
│   │   ├── ly_do_tu_choi.py
│   │   └── esp32.py                                    Giao tiếp ESP32 qua USB Serial: liệt kê cổng, kết nối, các lệnh
│   ├── giao_dien/
│   │   ├── cua_so_chinh.py
│   │   ├── the_ma_hoa.py
│   │   │
│   │   ├── khung_esp32.py
│   │   ├── the_kiem_thu.py
│   │   ├── bang_kat.py                                 Nạp bộ test
│   │   ├── bang_kich_ban.py                            Chạy kịch bản trên các vector đang chọn
│   │   ├── in_ket_qua.py                               In chi tiết vector và bảng kết quả kịch bản
│   │   └── thanh_phan.py                               Thành phần dùng chung: ô nhập hex / văn bản, khung Kết quả
│   └── requirements.txt                                Thư viện cần cài: pyserial==3.5
└── firmware_esp32/
    ├── core/                                           Lõi C
    │   ├── l_ascon2_layer.h                            Macro L_ASCON2_LAYER: tầng L_Ascon2
    │   ├── ascon_perm.c, ascon_perm.h                  Hoán vị Ascon-p với tầng gốc hoặc L_Ascon2
    │   ├── ascon_aead.c, ascon_aead.h                  Ascon-AEAD128: aead_encrypt, aead_decrypt
    │   ├── serial_cmd.c, serial_cmd.h                  Lệnh /ping /enc /dec /bench
    │   ├── selftest.c, selftest.h
    │   ├── sha256.c, sha256.h
    │   └── platform.h
    └── esp32/
        ├── platformio.ini                              Cấu hình build PlatformIO
        ├── env_info.py                                 Ghi phiên bản nền tảng, trình biên dịch, cờ build vào firmware
        └── src/
            ├── main.cpp
            └── plat_esp32.cpp                          Cài platform.h cho ESP32: thanh ghi CCOUNT, tắt/bật ngắt, Serial
```

## Chạy ứng dụng

### Cài thư viện

Ứng dụng cần Python 3 và thư viện **pySerial 3.5**
([PyPI](https://pypi.org/project/pyserial/3.5/), [mã nguồn](https://github.com/pyserial/pyserial)).
Python không có sẵn cách mở cổng COM; `esp32.py` dùng pySerial để nói chuyện với ESP32.

```bat
cd aead_app
pip install -r requirements.txt
```

### Mở giao diện

```bat
cd aead_app
L_Ascon2.bat
```

### Firmware

Cần PlatformIO (CLI hoặc extension PlatformIO IDE của VS Code).

```bat
cd firmware_esp32\esp32
~/.platformio/penv/Scripts/pio.exe run -e esp32dev
~/.platformio/penv/Scripts/pio.exe run -e esp32dev -t upload --upload-port COM3
```

Sau khi nạp: cắm board, mở ứng dụng, chọn cổng COM và bấm _Kết nối_ trong khung chức năng Thiết bị ESP32.
