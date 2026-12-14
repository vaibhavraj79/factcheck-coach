from PIL import Image
def extract_text(file):
    img = Image.open(file).convert("RGB")
    try:
        import pytesseract
        t = pytesseract.image_to_string(img, lang="eng+hin")
    except Exception:
        try:
            import pytesseract; t = pytesseract.image_to_string(img)
        except Exception:
            try:
                import easyocr, numpy as np
                t = " ".join(easyocr.Reader(["en", "hi"], gpu=False).readtext(np.array(img), detail=0))
            except Exception:
                return ""
    return " ".join(t.split())
