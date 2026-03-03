import tkinter as tk
from tkinter import filedialog, messagebox
import struct      
import os          
import tempfile    
import heapq       
import time        
import math        

class MergeVsExternalVisualizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("So sánh: In-memory Merge Sort vs External Sort")
        self.root.geometry("1100x800")
        
        self.filepath = "" 
        self.file_size_bytes = 0
        self.num_elements = 0
        self.max_val = 1
        self.is_small_file = False 
        
        # Bảng màu cho External Sort
        self.CHUNK_COLORS = [
            "#e6194B", "#3cb44b", "#ffe119", "#4363d8", "#f58231", 
            "#911eb4", "#42d4f4", "#f032e6", "#bfef45", "#fabed4", 
            "#469990", "#dcbeff", "#9A6324", "#800000", "#aaffc3"
        ]
        
        # --- GIAO DIỆN CHÍNH ---
        ctrl_frame = tk.Frame(root)
        ctrl_frame.pack(pady=10)
        
        self.btn_load = tk.Button(ctrl_frame, text="1. Chọn tập tin (.bin)", command=self.load_file, font=('Arial', 11))
        self.btn_load.pack(side=tk.LEFT, padx=5)
        
        self.btn_sort = tk.Button(ctrl_frame, text="2. Bắt đầu So sánh", command=self.start_comparison, state=tk.DISABLED, font=('Arial', 11, 'bold'), fg="red")
        self.btn_sort.pack(side=tk.LEFT, padx=5)
        
        self.delay_scale = tk.Scale(ctrl_frame, from_=0.0, to=1.0, resolution=0.01, orient=tk.HORIZONTAL, label="Thời gian trễ (giây)", length=150)
        self.delay_scale.set(0.02) 
        self.delay_scale.pack(side=tk.LEFT, padx=15)
        
        # Ô NHẬP SỐ CHUNKS CHO EXTERNAL SORT (Đã sửa lỗi Spinbox)
        tk.Label(ctrl_frame, text="Số chunks (K):", font=('Arial', 10)).pack(side=tk.LEFT, padx=(15, 2))
        self.spin_chunks = tk.Spinbox(ctrl_frame, from_=2, to=50, width=5, font=('Arial', 11))
        self.spin_chunks.delete(0, tk.END) # Xóa nội dung hiện có
        self.spin_chunks.insert(0, "4")    # Chèn số 4 làm mặc định
        self.spin_chunks.pack(side=tk.LEFT, padx=2)
        
        self.lbl_status = tk.Label(root, text="Chưa tải file", font=('Arial', 10, 'bold'), fg="blue")
        self.lbl_status.pack()
        
        # Khung chứa 2 Canvas
        self.viz_frame = tk.Frame(root)
        
        # [Trái] Merge Sort
        left_frame = tk.LabelFrame(self.viz_frame, text="[1] In-memory Merge Sort", font=('Arial', 10, 'bold'), fg="blue")
        left_frame.pack(side=tk.LEFT, padx=10)
        self.canvas_merge = tk.Canvas(left_frame, width=500, height=350, bg="white")
        self.canvas_merge.pack()
        
        # [Phải] External Sort
        right_frame = tk.LabelFrame(self.viz_frame, text="[2] External Sort (Disk-based)", font=('Arial', 10, 'bold'), fg="green")
        right_frame.pack(side=tk.LEFT, padx=10)
        self.canvas_external = tk.Canvas(right_frame, width=500, height=350, bg="white")
        self.canvas_external.pack()
        
        # Khung Nhật ký
        log_frame = tk.Frame(root)
        log_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        tk.Label(log_frame, text="Nhật ký các bước chạy (Log):", font=('Arial', 10, 'bold')).pack(anchor="w", padx=20)
        
        self.txt_log = tk.Text(log_frame, height=10, width=120, font=('Consolas', 10))
        self.txt_log.pack(pady=5, padx=20, fill=tk.BOTH, expand=True)

    def log_msg(self, message):
        self.txt_log.insert(tk.END, message + "\n")
        self.txt_log.see(tk.END) 
        self.root.update()       

    def load_file(self):
        self.filepath = filedialog.askopenfilename(filetypes=[("Binary Files", "*.bin"), ("All Files", "*.*")])
        if not self.filepath: return 
            
        self.file_size_bytes = os.path.getsize(self.filepath)
        self.num_elements = self.file_size_bytes // 8 
        
        self.txt_log.delete(1.0, tk.END) 
        self.canvas_merge.delete("all")
        self.canvas_external.delete("all")
        
        self.log_msg(f"[*] Đã chọn file: {self.filepath.split('/')[-1]}")
        self.log_msg(f"[*] Tổng số phần tử: {self.num_elements}")
        
        self.is_small_file = self.num_elements <= 400
        
        if self.is_small_file:
            with open(self.filepath, 'rb') as f:
                bytes_read = f.read()
                if bytes_read:
                    initial_data = list(struct.unpack(f'{self.num_elements}d', bytes_read))
                    self.max_val = max(initial_data) if initial_data else 1
            
            self.viz_frame.pack(pady=10)
            
            initial_colors = ["gray"] * self.num_elements
            self.draw_chart(self.canvas_merge, initial_data, initial_colors, self.max_val)
            self.draw_chart(self.canvas_external, initial_data, initial_colors, self.max_val)
            
            self.lbl_status.config(text=f"Sẵn sàng so sánh {self.num_elements} phần tử.", fg="blue")
        else:
            self.viz_frame.pack_forget()
            self.lbl_status.config(text=f"Tập tin > 400 phần tử. Chỉ chạy ngầm.", fg="blue")

        self.btn_sort.config(state=tk.NORMAL)

    def draw_chart(self, canvas, data, color_list, max_val, highlight_idx_list=None):
        if highlight_idx_list is None: highlight_idx_list = []
        canvas.delete("all") 
        if not data: return

        c_width = float(canvas.cget("width"))
        c_height = float(canvas.cget("height"))
        
        total_elements = self.num_elements if self.num_elements > 0 else len(data)
        bar_width = c_width / total_elements
        outline_color = "black" if total_elements <= 100 else ""
        
        for i, val in enumerate(data):
            x0 = i * bar_width
            y0 = c_height - (val / max_val) * (c_height - 20)
            x1 = (i + 1) * bar_width
            y1 = c_height
            
            current_color = "black" if i in highlight_idx_list else color_list[i]
            canvas.create_rectangle(x0, y0, x1, y1, fill=current_color, outline=outline_color)

    def start_comparison(self):
        self.btn_sort.config(state=tk.DISABLED)
        self.btn_load.config(state=tk.DISABLED)
        self.txt_log.delete(1.0, tk.END)
        
        self.log_msg(f"=== BẮT ĐẦU TRẬN ĐẤU: MERGE SORT vs EXTERNAL SORT ===")
        
        time_merge = self.run_merge_sort()
        time_external = self.run_external_sort()
        
        self.log_msg("\n=== KẾT QUẢ SO SÁNH ===")
        self.log_msg(f"⏱ Merge Sort (In-memory) : {time_merge:.4f} giây")
        self.log_msg(f"⏱ External Sort (Disk)   : {time_external:.4f} giây")
        
        self.lbl_status.config(text="Đã hoàn tất so sánh!", fg="green")
        
        self.btn_sort.config(state=tk.NORMAL)
        self.btn_load.config(state=tk.NORMAL)

    # ==========================================
    # 1. THUẬT TOÁN MERGE SORT (IN-MEMORY)
    # ==========================================
    def run_merge_sort(self):
        self.log_msg("\n[1/2] Đang chạy In-memory MERGE SORT...")
        out_path = self.filepath.replace(".bin", "_mergesort.bin")
        delay = self.delay_scale.get() 
        
        with open(self.filepath, 'rb') as f:
            data_bytes = f.read()
            arr = list(struct.unpack(f'{self.num_elements}d', data_bytes))
            
        start_time = time.time()
        color_arr = ["#4287f5"] * self.num_elements
        
        def merge_sort_visual(l, r):
            if l < r:
                m = l + (r - l) // 2
                merge_sort_visual(l, m)
                merge_sort_visual(m + 1, r)
                merge_visual(l, m, r)

        def merge_visual(l, m, r):
            n1 = m - l + 1
            n2 = r - m
            L = arr[l:m+1]
            R = arr[m+1:r+1]
            
            i = 0
            j = 0
            k = l
            
            if self.is_small_file:
                for idx in range(l, r + 1): color_arr[idx] = "orange"
                self.draw_chart(self.canvas_merge, arr, color_arr, self.max_val)
                self.root.update()
                if delay > 0: time.sleep(delay)
            
            while i < n1 and j < n2:
                if L[i] <= R[j]:
                    arr[k] = L[i]
                    i += 1
                else:
                    arr[k] = R[j]
                    j += 1
                
                if self.is_small_file:
                    self.draw_chart(self.canvas_merge, arr, color_arr, self.max_val, highlight_idx_list=[k])
                    self.root.update()
                    if delay > 0: time.sleep(delay / 2) 
                k += 1
                
            while i < n1:
                arr[k] = L[i]
                i += 1
                if self.is_small_file:
                    self.draw_chart(self.canvas_merge, arr, color_arr, self.max_val, highlight_idx_list=[k])
                    self.root.update()
                k += 1
                
            while j < n2:
                arr[k] = R[j]
                j += 1
                if self.is_small_file:
                    self.draw_chart(self.canvas_merge, arr, color_arr, self.max_val, highlight_idx_list=[k])
                    self.root.update()
                k += 1
                
            if self.is_small_file:
                for idx in range(l, r + 1): color_arr[idx] = "#4287f5"
                self.draw_chart(self.canvas_merge, arr, color_arr, self.max_val)
                self.root.update()

        merge_sort_visual(0, self.num_elements - 1)
        end_time = time.time()
        
        with open(out_path, 'wb') as f: 
            f.write(struct.pack(f'{self.num_elements}d', *arr))
            
        self.log_msg(f"  -> Xong Merge Sort.")
        return end_time - start_time

    # ==========================================
    # 2. THUẬT TOÁN EXTERNAL SORT (DISK-BASED)
    # ==========================================
    def run_external_sort(self):
        self.log_msg("\n[2/2] Đang chạy EXTERNAL SORT (Chia file lớn)...")
        out_path = self.filepath.replace(".bin", "_externalsort.bin")
        delay = self.delay_scale.get() 
        
        # TÍNH TOÁN KÍCH THƯỚC CHUNK DỰA TRÊN YÊU CẦU CỦA NGƯỜI DÙNG
        try:
            target_chunks = int(self.spin_chunks.get())
            if target_chunks < 1: target_chunks = 1
        except ValueError:
            target_chunks = 4 # Giá trị mặc định nếu người dùng nhập sai
            
        # Dùng math.ceil để đảm bảo các phần tử lẻ được đẩy vào chunk cuối cùng
        chunk_size = math.ceil(self.num_elements / target_chunks)
        if chunk_size == 0: chunk_size = 1 # Chống lỗi chia 0 nếu file trống
            
        temp_files = [] 
        start_time = time.time()
        
        display_arr = []
        color_arr = []
        if self.is_small_file:
            with open(self.filepath, 'rb') as f:
                display_arr = list(struct.unpack(f'{self.num_elements}d', f.read()))
                color_arr = ["gray"] * self.num_elements

        # PHASE 1: SPLIT
        self.log_msg(f"  -> [Phase 1] Cắt mảng thành {target_chunks} chunks (Mỗi chunk tối đa {chunk_size} pt)...")
        with open(self.filepath, 'rb') as f_in:
            chunk_idx = 0
            while True:
                bytes_read = f_in.read(chunk_size * 8)
                if not bytes_read: break
                
                n_chunk = len(bytes_read) // 8
                chunk_data = list(struct.unpack(f'{n_chunk}d', bytes_read))
                chunk_data.sort() 
                
                if self.is_small_file:
                    start_idx = chunk_idx * chunk_size
                    end_idx = start_idx + n_chunk
                    display_arr[start_idx:end_idx] = chunk_data
                    
                    chunk_color = self.CHUNK_COLORS[chunk_idx % len(self.CHUNK_COLORS)]
                    color_arr[start_idx:end_idx] = [chunk_color] * n_chunk
                    
                    self.draw_chart(self.canvas_external, display_arr, color_arr, self.max_val, highlight_idx_list=list(range(start_idx, end_idx)))
                    self.root.update()
                    if delay > 0: time.sleep(delay + 0.2) 
                
                fd, temp_path = tempfile.mkstemp(suffix='.bin')
                with open(temp_path, 'wb') as f_temp:
                    f_temp.write(struct.pack(f'{n_chunk}d', *chunk_data))
                os.close(fd)
                
                temp_files.append(temp_path)
                chunk_idx += 1
                
        # PHASE 2: MERGE
        self.log_msg(f"  -> [Phase 2] Trộn {len(temp_files)} file tạm qua Min-Heap...")
        heap = []             
        file_pointers = []    
        
        merged_arr = []
        merged_colors = []
        
        try:
            for i, temp_path in enumerate(temp_files):
                f = open(temp_path, 'rb')
                file_pointers.append(f)
                
                bytes_read = f.read(8)
                if bytes_read:
                    val = struct.unpack('d', bytes_read)[0]
                    heapq.heappush(heap, (val, i))
            
            with open(out_path, 'wb') as f_out:
                count = 0
                while heap:
                    min_val, file_index = heapq.heappop(heap)
                    f_out.write(struct.pack('d', min_val))
                    
                    if self.is_small_file:
                        merged_arr.append(min_val)
                        original_color = self.CHUNK_COLORS[file_index % len(self.CHUNK_COLORS)]
                        merged_colors.append(original_color)
                        
                        self.draw_chart(self.canvas_external, merged_arr, merged_colors, self.max_val, highlight_idx_list=[count])
                        self.root.update()
                        if delay > 0: time.sleep(delay)
                            
                    count += 1
                    
                    f = file_pointers[file_index]
                    bytes_read = f.read(8)
                    if bytes_read:
                        next_val = struct.unpack('d', bytes_read)[0]
                        heapq.heappush(heap, (next_val, file_index))
                        
            if self.is_small_file:
                self.draw_chart(self.canvas_external, merged_arr, merged_colors, self.max_val)
                self.root.update()
                
        finally:
            for f in file_pointers: f.close()
            for temp_path in temp_files:
                if os.path.exists(temp_path): os.remove(temp_path)
                
        end_time = time.time()
        self.log_msg(f"  -> Xong External Sort.")
        return end_time - start_time

if __name__ == "__main__":
    root = tk.Tk()
    app = MergeVsExternalVisualizerApp(root)
    root.mainloop()