import requests

url = "https://drive.usercontent.google.com/download?id=1jwE1clnkastOQ0CcsMEY0S8mavcJwJDo&export=download"
outfile = "mobilefacenet.onnx"

print("Downloading MobileFaceNet (7MB)...")

with requests.get(url, stream=True) as r:
    r.raise_for_status()
    with open(outfile, "wb") as f:
        for chunk in r.iter_content(chunk_size=1024*1024):
            f.write(chunk)

print("Done! Saved as mobilefacenet.onnx")
