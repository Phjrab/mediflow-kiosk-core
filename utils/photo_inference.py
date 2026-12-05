"""Run one trusted Keras classifier outside the kiosk's PyTorch process."""
import io
import json
import sys

from .photo_models import MODELS, model_path, verify_model


def predict(model, image_bytes):
    from PIL import Image, ImageCms, ImageOps
    import numpy as np
    import tensorflow as tf

    with Image.open(io.BytesIO(image_bytes)) as source:
        if source.width * source.height > 24000000:
            raise ValueError('2400만 화소 이하 이미지를 사용해 주세요.')
        if model['policy'] == 'smartphone':
            image = ImageOps.exif_transpose(source).convert('RGB')
            profile = source.info.get('icc_profile')
            if profile:
                image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                                  ImageCms.createProfile('sRGB'), outputMode='RGB')
            pixels = tf.convert_to_tensor(np.asarray(image))
        elif source.format == 'WEBP':
            pixels = tf.convert_to_tensor(np.asarray(source.convert('RGB')))
        else:
            pixels = tf.io.decode_image(image_bytes, channels=3, expand_animations=False)
    if model['policy'] in ('center_square', 'smartphone'):
        height, width = map(int, pixels.shape[:2])
        side = min(height, width)
        pixels = tf.image.crop_to_bounding_box(pixels, (height-side)//2, (width-side)//2, side, side)
    size = model['size']
    inputs = tf.image.resize(pixels, [size, size], method='bilinear', antialias=False)[None, ...]
    verify_model(model)
    classifier = tf.keras.models.load_model(model_path(model), compile=False, safe_mode=True)
    if tuple(classifier.input_shape[1:]) != (size, size, 3):
        raise RuntimeError('모델 입력 크기가 일치하지 않습니다.')
    outputs = classifier(inputs, training=False)
    if model['output'] == 'sum_logits_softmax':
        if not isinstance(outputs, (list, tuple)) or len(outputs) != 4:
            raise RuntimeError('PMG 모델 출력 형식이 일치하지 않습니다.')
        outputs = tf.nn.softmax(tf.add_n(outputs), axis=-1)
    values = np.asarray(outputs)
    if (values.shape != (1, len(model['classes'])) or not np.isfinite(values).all()
            or (values < 0).any() or (values > 1).any() or not np.isclose(values.sum(), 1, atol=1e-5)):
        raise RuntimeError('모델의 분류 점수를 확인할 수 없습니다.')
    scores = dict(zip(model['classes'], map(float, values[0])))
    return {'model_id': model['id'], 'model_name': model['title'], 'modality': model['modality'],
            'scores': scores, 'top_class': max(scores, key=scores.get)}


if __name__ == '__main__':
    print(json.dumps(predict(MODELS[sys.argv[1]], sys.stdin.buffer.read()), ensure_ascii=False))
