cd ../
rem 依赖见 README（Python 3.10+，numpy / pillow / opencv-python-headless 使用当前版本）。
rem 新版 opencv-python-headless 已不再附带 cv2/data 目录，也没有 cv2.cv2 子模块，
rem 因此去掉了 --include-data-dir=".venv/Lib/site-packages/cv2/data=cv2/data"
rem 与 --include-module=cv2.cv2；人脸检测模型放在 assets/models，随 assets 一起打包。
nuitka --standalone ^
--assume-yes-for-downloads ^
--include-data-dir="assets=assets" ^
--windows-icon-from-ico="assets/img/logo.ico" ^
--noinclude-dlls=cv2/opencv_videoio_*.dll ^
--noinclude-dlls=cv2/opencv_ffmpeg*.dll ^
--include-module=cv2 ^
--show-progress ^
--enable-plugin=tk-inter ^
--onefile-no-compression ^
--output-dir=build/dev ^
--output-filename=main-dev.exe ^
--run ^
main.py
