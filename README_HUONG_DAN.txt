TEN CHINH THUC CUA DU AN
-------------------------
HỆ THỐNG AI-SAFETY MONITOR CẢNH BÁO SỚM HÀNH VI BẤT THƯỜNG NHẰM HỖ TRỢ GIÁM SÁT AN TOÀN ĐA BỐI CẢNH

TEN NGAN: AI-Safety Monitor
TEN TIENG ANH: AI-Safety Monitor: An AI-Based Early Warning System for Abnormal Behavior in Multi-Context Safety Monitoring

AI SAFETY MONITOR - FINAL CONTEST UI V2 CHECKED
================================================

BAN NAY DA DUOC KIEM TRA CO CAC MUC MOI:
- Ten ung dung: AI Safety Monitor
- Logo truong trong sidebar va header
- Menu moi: Dashboard va Nhom tac gia
- Bao cao HTML co logo
- Da bo phan: Y nghia khi trinh bay vong chung ket

LUU Y QUAN TRONG:
Hay giai nen ZIP moi nay vao mot thu muc moi, sau do chay RUN_APP.bat trong thu muc AI_Safety_Monitor_V2_CHECKED_Final.
Neu trinh duyet van hien giao dien cu, bam Ctrl + F5 hoac dong tab cu roi mo lai.

AI SAFETY MONITOR MULTI-CONTEXT - HUONG DAN SU DUNG
===================================================

1. MUC TIEU
-----------
Phan mem demo AI canh bao an toan bang thi giac may tinh.
Ban nang cap nay ho tro nhieu boi canh ung dung:
- Truong hoc
- Nha dan
- Cong vien
- Ben xe
- Benh vien / Vien duong lao
- Nha may / Khu cong nghiep
- Trung tam thuong mai
- Ky tuc xa / Khu dan cu

2. CHUC NANG CHINH
------------------
- Upload video demo de phan tich.
- Lay hinh anh tu webcam hoac camera IP / RTSP / HTTP de detect realtime.
- YOLO person detection de phat hien nguoi.
- YOLO + Pose estimation de phan tich tu the co the.
- Canh bao bao luc / xo xat dua tren it nhat 2 nguoi, khoang cach gan, tiep xuc, chuyen dong tay/than tren va xac nhan nhieu frame.
- Canh bao te nga dua tren pose estimation, dang nam ngang, vi tri thap va chuyen dong truoc do.
- Chon boi canh ung dung de tu dong goi y nguong phat hien phu hop.
- Xuat su kien CSV va bao cao TXT.

3. CACH CHAY
------------
Buoc 1: Giai nen file ZIP.
Buoc 2: Bam INSTALL_FIRST.bat de cai thu vien.
Buoc 3: Bam RUN_APP.bat de mo phan mem.
Buoc 4: Trinh duyet se tu dong mo giao dien Streamlit.

4. LUU Y MODEL YOLO
-------------------
Lan dau chay can co Internet de tu tai cac model:
- yolov8n.pt
- yolov8n-pose.pt

Neu may cau hinh yeu, co the chon Detection engine = Motion demo hoac YOLO person detection.
Neu muon chinh xac hon, chon YOLO + Pose estimation.

5. NHAN DIEN THUONG HIEU
------------------------
- Ten ung dung da duoc cap nhat thanh: AI Safety Monitor.
- Tich hop logo truong THCS Quang Trung trong giao dien.
- Giao dien duoc toi uu lai theo huong dep hon, ro rang hon va chuyen nghiep hon.

6. LINK RTSP MAU
----------------
rtsp://username:password@192.168.1.10:554/stream1
rtsp://username:password@192.168.1.10:554/cam/realmonitor?channel=1&subtype=0

Nen thu link RTSP bang VLC truoc khi chay trong phan mem.


7. BAN NANG CAP GIAO DIEN CHUNG KET
-----------------------------------
- Them trang Dashboard tong quan dep hon.
- Them trang Nhom tac gia va don vi.
- Cho phep cap nhat thong tin tac gia tren giao dien.
- Them nut xuat bao cao HTML co logo truong va ten cuoc thi.
- Giao dien duoc toi uu theo huong san pham du thi, sang va chuyen nghiep hon.


8. CHUC NANG DETECT PERSON HIGHLIGHT
------------------------------------
- Khi chon YOLO person detection hoac YOLO + Pose estimation, phan mem co tuy chon:
  "Highlight / to do nguoi khi phat hien".
- Khi phat hien nguoi, he thong se ve khung mau do, phu lop do trong suot va hien thi nhan PERSON.
- Chuc nang nay giup khach hang/hoi dong de quan sat ket qua nhan dien nguoi trong luc demo.


9. PHAT HIEN TE NGA BAT BUOC TRONG MOI BOI CANH
-----------------------------------------------
- Tat ca cac boi canh ung dung deu co chuc nang phat hien te nga.
- Boi canh khac nhau chi thay doi nguong va muc uu tien canh bao.
- Phat hien te nga luon duoc duy tri cho: truong hoc, nha dan, cong vien, ben xe, benh vien, nha may, trung tam thuong mai, ky tuc xa/khu dan cu.


10. KET NOI 4 CAMERA REALTIME TU DAU GHI
----------------------------------------
- Vao menu "4 Camera realtime".
- Nhap IP dau ghi, username, password.
- Chon loai dau ghi: Dahua/KBVision/Generic Dahua hoac Hikvision/Hilook.
- Nhap danh sach 4 kenh, vi du: 1,2,3,4 hoac 3,4,5,6.
- Nen chon Sub stream de chay AI muot hon.
- Phan mem se hien thi 4 camera dang luoi 2x2 va phan tich AI tren tung camera.


11. NHAN CANH BAO THEO BOI CANH
--------------------------------
- Neu boi canh la Truong hoc, canh bao kiem tra hien thi la: Teacher Check.
- Voi cac boi canh khac, canh bao kiem tra hien thi la: Need Check.
- Muc dich: giu dung y nghia giao vien kiem tra trong truong hoc, va dung nhan tong quat hon cho nha dan, cong vien, ben xe, benh vien, nha may...


12. SUA LOI KEYERROR SENSITIVITY - 4 CAMERA
-------------------------------------------
- Da sua loi khi chay 4 Camera realtime voi che do YOLO/YOLO + Pose.
- Trang 4 camera nay tu dong goi dung ham xu ly:
  + Motion demo: dung cau hinh sensitivity.
  + YOLO/YOLO + Pose: dung ham AI, khong can sensitivity.


13. GIAO DIEN THUONG MAI V9
---------------------------
- Cap nhat giao dien theo phong cach phan mem thuong mai.
- Sidebar nen xanh dam, header hien dai, dashboard KPI, hero banner va feature cards.
- Bo cuc trang ro rang hon, mau sac dong bo hon, phu hop demo truoc giam khao/khach hang.
- Giu nguyen cac chuc nang AI, camera realtime, 4 camera, detect person highlight va bao cao.


14. SUA LOI SIDEBAR V10
-----------------------
- Toi uu lai sidebar de hien thi day du menu/trang thai tren man hinh nho.
- Thu gon logo, text mo ta, hop boi canh va menu.
- Them vung cuon rieng cho menu de tranh bi che cac muc ben duoi.


15. CAP NHAT TAC GIA VA MAU CHU BOI CANH V11
--------------------------------------------
- Doi mau chu trong o chon Boi canh ung dung sang mau do de de nhin tren nen xanh dam.
- Cap nhat san danh sach nhom tac gia:
  1. Nguyen Vu Tram Anh - 09/09/2009 - Lop 11D3, Truong THPT Doan Ket
  2. Phuong Minh Hoang - 16/02/2012 - Lop 8A2, Truong THCS Quang Trung
  3. Pham My Tam - 03/01/2012 - Truong THCS Quang Trung
- Bo sung bang nhom tac gia trong trang Nhom tac gia va bao cao HTML.


16. VIDEO INPUT OPTIONS V12
---------------------------
- Bo sung 3 tuy chon nguon video dau vao:
  1. Tai video tu may tinh.
  2. Link YouTube.
  3. Link video truc tiep / video URL / RTSP.
- YouTube su dung thu vien yt-dlp, can Internet khi tai video.
- Link video truc tiep nen dung file MP4/MOV/MKV hoac stream RTSP/HTTP on dinh.
- Neu dung camera RTSP thoi gian thuc, nen vao menu Camera realtime hoac 4 Camera realtime.


17. SUA LOI YOUTUBE YT-DLP V13
------------------------------
- Sua loi: No module named yt_dlp.
- Khi chay link YouTube, neu may chua co yt-dlp, phan mem se tu cai bang Python hien tai.
- Neu tu cai khong duoc, chay thu cong:
  python -m pip install --upgrade yt-dlp
- Sau do mo lai RUN_APP.bat.


18. SUA LOI PATH V14
--------------------
- Sua loi khi tai YouTube: name 'Path' is not defined.
- Bo sung import pathlib.Path trong file app.py.


19. EMAIL REPORT V15
--------------------
- Bo sung chuc nang gui bao cao qua email.
- Email nguoi nhan mac dinh: lanhautoman@gmail.com.
- Neu dung Gmail de gui, can dung App Password, khong dung mat khau Gmail thong thuong.
- Da xoa menu/chuc nang 4 Camera realtime theo yeu cau.


20. AUTO EMAIL HTML REPORT V16
------------------------------
- Sau khi phan tich video xong, he thong co the tu dong gui bao cao HTML co logo qua email.
- Email nguoi nhan mac dinh: lanhautoman@gmail.com.
- Bao cao duoc gui duoi dang file dinh kem: Bao_cao_AI_Safety_Monitor_Co_Logo.html.
- Can cau hinh email gui va App Password truoc trong trang Bao cao.
- Co checkbox bat/tat: Tu dong gui bao cao HTML sau khi phan tich video xong.


21. DEFAULT EMAIL V17
---------------------
- Da cau hinh san email gui mac dinh: editoral.technology.team@gmail.com
- Da bat san chuc nang tu dong gui bao cao HTML co logo sau khi phan tich video xong.
- Email nguoi nhan mac dinh: lanhautoman@gmail.com.
- Luu y: App Password duoc luu trong phan mem theo yeu cau nguoi dung. Khi chia se phan mem cho nguoi khac, nen xoa hoac doi App Password.


22. AUTO EMAIL FIX V18
----------------------
- Sua loi nut gui thu cong gui duoc email nhung sau khi phan tich video khong tu dong gui.
- Sau khi xu ly video xong, he thong goi truc tiep ham auto_send_html_report_after_analysis().
- Bao cao HTML co logo duoc dinh kem vao email tu dong.
- Neu gui tu dong loi, phan mem hien thong bao loi ngay trong trang Giam sat video.


23. SAVE RECIPIENT EMAIL V19
----------------------------
- Sua loi o Email nguoi nhan: nhap email moi nhung he thong khong cap nhat.
- Bo sung nut "Luu email" de luu dia chi nguoi nhan moi.
- Email da luu se duoc dung cho ca gui thu cong va gui tu dong sau khi phan tich video.
- Bo sung file email_settings.json de luu cau hinh email trong thu muc phan mem.
- Bo sung nut "Luu cau hinh email gui" de luu SMTP, email gui va App Password.


24. GITHUB DEPLOY V20
---------------------
- Tao ban san sang day len GitHub.
- Them .gitignore de khong day email_settings.json va .streamlit/secrets.toml.
- Them .streamlit/secrets.toml.example.
- Them README_GITHUB_DEPLOY.md.
- Xoa App Password mac dinh khoi code de tranh lo thong tin khi day len GitHub.
- App doc email/App Password tu Streamlit Secrets hoac bien moi truong.
