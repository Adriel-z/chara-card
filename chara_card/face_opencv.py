import os

import cv2

from utils import res_util

# 项目自带的人脸检测模型（OpenCV 官方 YuNet，ONNX 格式）。
#
# 说明：旧实现用的是 Haar 级联 cv2.CascadeClassifier + cv2/data 里的 XML，但
#   1) 新版 opencv-python-headless 已经不再附带 cv2/data/haarcascade_*.xml；
#   2) OpenCV 5 直接移除了 CascadeClassifier，只保留 FaceDetectorYN。
# 因此这里改用 FaceDetectorYN（OpenCV >= 4.5.4 均可用），
# 模型文件随 assets 一起打包，不依赖 OpenCV 的数据目录。
BUNDLED_MODEL = 'models/face_detection_yunet_2023mar.onnx'
DEFAULT_SCORE_THRESHOLD = 0.7
DEFAULT_NMS_THRESHOLD = 0.3
DEFAULT_TOP_K = 5000


def get_face_model_path():
    """返回人脸检测模型路径（随项目 assets 分发）"""
    return res_util.get_assets_path(BUNDLED_MODEL)


def create_face_detector(width, height):
    """创建人脸检测器；当前 OpenCV 不支持或模型缺失时返回 None"""
    if not hasattr(cv2, 'FaceDetectorYN'):
        print('错误：当前 OpenCV 不支持 FaceDetectorYN，请升级 opencv-python-headless（>= 4.5.4）')
        return None

    model_path = get_face_model_path()
    if not os.path.exists(model_path):
        print('错误：找不到人脸检测模型 %s' % model_path)
        return None

    return cv2.FaceDetectorYN.create(
        model_path,
        '',
        (int(width), int(height)),
        DEFAULT_SCORE_THRESHOLD,
        DEFAULT_NMS_THRESHOLD,
        DEFAULT_TOP_K,
    )


def detect_face_box(img):
    """检测置信度最高的人脸。

    :return: (x, y, w, h)，未检测到或环境不支持时返回 None
    """
    height, width = img.shape[:2]
    detector = create_face_detector(width, height)
    if detector is None:
        return None

    _, faces = detector.detect(img)
    if faces is None or len(faces) == 0:
        return None

    # 每行 15 个值：x, y, w, h, 5 个关键点(x,y), 置信度
    best = max(faces, key=lambda face: float(face[-1]))
    x, y, w, h = (int(round(float(value))) for value in best[:4])
    if w <= 0 or h <= 0:
        return None
    return x, y, w, h


def crop_face_opencv(input_img_path, output_img_path, expand_rate=0.5, height_rate=1.333):
    """从图片中抠取人脸并保存。

    :return: 是否成功抠出人脸。失败（读不到图片、模型缺失、未检测到人脸）时返回 False，
             调用方必须据此回退到原图，不能再盲目打开输出文件。
    """
    # 1. 读取图片
    img = cv2.imread(input_img_path)
    if img is None:
        print('错误：无法读取图片 %s' % input_img_path)
        return False

    # 2. 检测人脸
    box = detect_face_box(img)
    if box is None:
        print('未检测到人脸')
        return False

    # 3. 裁剪第一个人脸（取置信度最高的）
    x, y, w, h = box

    # 扩大裁剪范围（避免裁剪到人脸边缘，可选）
    expand = int(w * expand_rate)
    x = max(0, x - expand)
    y = max(0, y - expand)
    w = w + 2 * expand
    h = h + 2 * expand

    # 比例 = 高/宽
    h = int(h * height_rate)
    # 上移：增加高度的1/2
    # y = y - int(h * (height_rate - 1) * 0.333)

    # 裁剪区域不能超出原图，否则 w/h 与实际像素不符，粘贴时会拉伸变形
    img_h, img_w = img.shape[:2]
    x = min(x, img_w - 1)
    y = min(y, img_h - 1)
    w = min(w, img_w - x)
    h = min(h, img_h - y)
    if w <= 0 or h <= 0:
        print('裁剪区域无效')
        return False

    face_img = img[y:y + h, x:x + w]  # 矩形裁剪
    if face_img.size == 0:
        print('裁剪区域为空')
        return False

    # 4. 保存抠图结果
    cv2.imwrite(output_img_path, face_img)
    print('人脸抠图完成，保存至：%s' % output_img_path)
    return True


if __name__ == '__main__':
    # 调用函数（替换为你的输入/输出路径）
    crop_face_opencv("input.jpeg", "output_opencv.jpg")
