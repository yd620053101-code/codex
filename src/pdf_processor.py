# -*- coding: utf-8 -*-
"""
PDF红头红章去除 - 核心处理引擎
通过渲染页面为图像，精确检测红色区域轮廓并用白色覆盖，然后重建PDF。
"""

import io
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image


@dataclass
class ProcessConfig:
    red_lower1: tuple = (0, 40, 40)
    red_upper1: tuple = (10, 255, 255)
    red_lower2: tuple = (160, 40, 40)
    red_upper2: tuple = (180, 255, 255)
    morph_kernel_size: int = 5
    dilate_iterations: int = 2
    min_red_area: int = 50
    render_dpi: int = 200
    max_workers: int = 4
    jpeg_quality: int = 85
    fill_color: tuple = (255, 255, 255)


def create_red_mask(hsv, config):
    mask1 = cv2.inRange(hsv, np.array(list(config.red_lower1)), np.array(list(config.red_upper1)))
    mask2 = cv2.inRange(hsv, np.array(list(config.red_lower2)), np.array(list(config.red_upper2)))
    mask = cv2.bitwise_or(mask1, mask2)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (config.morph_kernel_size, config.morph_kernel_size))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    if config.dilate_iterations > 0:
        dilate_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (config.morph_kernel_size, config.morph_kernel_size))
        mask = cv2.dilate(mask, dilate_kernel, iterations=config.dilate_iterations)
    return mask


def remove_red_regions(image_bgr, mask, config):
    if np.count_nonzero(mask) == 0:
        return image_bgr
    result = image_bgr.copy()
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < config.min_red_area:
            continue
        hull = cv2.convexHull(contour)
        cv2.drawContours(result, [hull], -1, config.fill_color, thickness=cv2.FILLED)
    return result


def process_page(page, config):
    mat = fitz.Matrix(config.render_dpi / 72, config.render_dpi / 72)
    pix = page.get_pixmap(matrix=mat)
    img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
    elif pix.n == 3:
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    elif pix.n == 1:
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
    else:
        raise ValueError(f"Unsupported channels: {pix.n}")
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    mask = create_red_mask(hsv, config)
    result = remove_red_regions(img_bgr, mask, config)
    _, jpeg_bytes = cv2.imencode(".jpg", result, [cv2.IMWRITE_JPEG_QUALITY, config.jpeg_quality])
    return jpeg_bytes.tobytes()


def process_pdf(input_path, output_path, config=None, progress_callback=None):
    if config is None:
        config = ProcessConfig()
    stats = {"total_pages": 0, "pages_with_red": 0, "pages_processed": 0, "success": False, "error": None}
    try:
        doc = fitz.open(input_path)
        stats["total_pages"] = len(doc)
    except Exception as e:
        stats["error"] = f"Cannot open PDF: {e}"
        return stats

    processed_images = [None] * len(doc)

    def _process_single(idx):
        try:
            page = doc[idx]
            jpeg_bytes = process_page(page, config)
            mat = fitz.Matrix(config.render_dpi / 72, config.render_dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            has_red = False
            if pix.n >= 3:
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR if pix.n == 4 else cv2.COLOR_RGB2BGR)
                hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
                red_mask = create_red_mask(hsv, config)
                has_red = np.count_nonzero(red_mask) > 0
            return idx, jpeg_bytes, has_red, None
        except Exception as e:
            return idx, None, False, str(e)

    with ThreadPoolExecutor(max_workers=config.max_workers) as executor:
        futures = {executor.submit(_process_single, i): i for i in range(len(doc))}
        for future in as_completed(futures):
            idx, jpeg_bytes, has_red, error = future.result()
            if error:
                if progress_callback:
                    progress_callback(idx, len(doc), f"Page {idx+1} failed: {error}")
                continue
            processed_images[idx] = jpeg_bytes
            if has_red:
                stats["pages_with_red"] += 1
            stats["pages_processed"] += 1
            if progress_callback:
                progress_callback(stats["pages_processed"], len(doc), f"Processing page {idx+1}/{len(doc)}")

    try:
        out_doc = fitz.open()
        for idx, jpeg_bytes in enumerate(processed_images):
            if jpeg_bytes is None:
                continue
            page = doc[idx]
            rect = page.rect
            new_page = out_doc.new_page(width=rect.width, height=rect.height)
            img_stream = io.BytesIO(jpeg_bytes)
            new_page.insert_image(rect, stream=img_stream)
        out_doc.save(output_path, garbage=4, deflate=True)
        out_doc.close()
        doc.close()
        stats["success"] = True
    except Exception as e:
        stats["error"] = f"Save failed: {e}"
        try:
            doc.close()
        except Exception:
            pass
    return stats


def batch_process_pdfs(input_paths, output_dir, config=None, progress_callback=None):
    results = []
    for i, path_input in enumerate(input_paths):
        filename = os.path.basename(path_input)
        name, ext = os.path.splitext(filename)
        output_path = os.path.join(output_dir, f"{name}_removed_red{ext}")
        if progress_callback:
            progress_callback(i, len(input_paths), f"[{i+1}/{len(input_paths)}] {filename}")
        result = process_pdf(path_input, output_path, config)
        result["input"] = path_input
        result["output"] = output_path
        results.append(result)
    return results
