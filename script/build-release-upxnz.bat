cd ../
rem 新版 opencv-python-headless 已不再附带 cv2/data 目录，人脸检测模型
rem 放在 assets/models，随 assets 一起打包，故不再需要单独 include cv2/data。
nuitka --standalone --onefile ^
--assume-yes-for-downloads ^
--windows-console-mode=attach ^
--include-data-dir="assets=assets" ^
--windows-icon-from-ico="assets/img/logo.ico" ^
--noinclude-dlls=cv2/opencv_videoio_*.dll ^
--noinclude-dlls=cv2/opencv_ffmpeg*.dll ^
--enable-plugin=tk-inter ^
--enable-plugin=upx ^
--onefile-no-compression ^
--output-dir=build/release-upxnz ^
--output-filename=main-release.exe ^
--run ^
main.py
