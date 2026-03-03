import struct
import random
import os

# 1. Lấy đường dẫn thư mục chứa chính file code này
thu_muc_code = os.path.dirname(os.path.abspath(__file__))

def create_binary_file(filename, num_elements):
    # 2. Nối đường dẫn thư mục code với tên file .bin
    duong_dan_luu_file = os.path.join(thu_muc_code, filename)
    
    # 3. Mở file bằng đường dẫn đầy đủ vừa tạo
    with open(duong_dan_luu_file, 'wb') as f:
        for _ in range(num_elements):
            val = random.uniform(1.0, 100.0) 
            f.write(struct.pack('d', val))
            
    print(f"Đã tạo file tại: {duong_dan_luu_file}")

# Chạy tạo 2 file mẫu
create_binary_file('small_data.bin', 20)
create_binary_file('large_data.bin', 200)