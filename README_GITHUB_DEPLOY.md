# AI-Safety Monitor - GitHub / Streamlit Deploy

## 1. Mục tiêu

Đây là bản **GitHub Deploy Ready** của AI-Safety Monitor. Bản này dùng để đẩy mã nguồn lên GitHub và triển khai trên Streamlit Community Cloud hoặc chạy từ GitHub về máy cá nhân.

> Lưu ý bảo mật: Không đưa App Password thật vào GitHub. Hãy cấu hình bằng Streamlit Secrets.

## 2. Cấu trúc file chính

- `app.py`: mã nguồn chính của phần mềm.
- `requirements.txt`: thư viện cần cài.
- `.gitignore`: loại trừ file nhạy cảm và file tạm.
- `.streamlit/secrets.toml.example`: mẫu cấu hình email.
- `RUN_APP.bat`: chạy app trên Windows.
- `INSTALL_FIRST.bat`: cài thư viện trên Windows.

## 3. Chạy thử trên máy tính

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Hoặc trên Windows:

1. Bấm `INSTALL_FIRST.bat`
2. Bấm `RUN_APP.bat`

## 4. Đẩy lên GitHub

```bash
git init
git add .
git commit -m "Initial AI-Safety Monitor deploy"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

## 5. Cấu hình Email Secrets trên Streamlit Cloud

Khi deploy trên Streamlit Community Cloud, vào:

**App → Settings → Secrets**

Dán nội dung sau, thay App Password thật:

```toml
DEFAULT_REPORT_RECIPIENT = "lanhautoman@gmail.com"
DEFAULT_SENDER_EMAIL = "editoral.technology.team@gmail.com"
DEFAULT_SENDER_APP_PASSWORD = "PASTE_YOUR_GMAIL_APP_PASSWORD_HERE"
```

## 6. Deploy trên Streamlit Community Cloud

1. Đăng nhập Streamlit Community Cloud.
2. Chọn **New app**.
3. Chọn repository GitHub.
4. Branch: `main`.
5. Main file path: `app.py`.
6. Bấm **Deploy**.
7. Vào **Settings → Secrets** để cấu hình email.

## 7. Lưu ý khi deploy online

- Upload video, link YouTube và link video trực tiếp có thể chạy trên cloud.
- Camera realtime từ webcam/RTSP nội bộ thường không hoạt động trên cloud nếu camera nằm trong mạng LAN cá nhân.
- Nếu muốn dùng camera nhà/trường, nên chạy app trên máy tính cùng mạng LAN với camera.
- Chức năng gửi email cần cấu hình đúng Gmail App Password trong Secrets.

## 8. Phiên bản

**COMMERCIAL UI V20 - GITHUB READY**
