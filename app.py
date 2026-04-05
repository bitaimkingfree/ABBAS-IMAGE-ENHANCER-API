from flask import Flask, request, jsonify
from io import BytesIO
import time
import requests
import os

app = Flask(__name__)

MAX_RETRIES = 30
RETRY_DELAY = 3


def enhance_image(image_url):
    try:
        # Download image
        img_response = requests.get(image_url, timeout=15)
        img_response.raise_for_status()
        image_data = BytesIO(img_response.content)

        # Upload
        upload_url = "https://photoai.imglarger.com/api/PhoAi/Upload"

        files = {
            "file": ("image.jpg", image_data, "image/jpeg")
        }

        data = {
            "type": "2",
            "scaleRadio": "2"
        }

        headers = {
            "User-Agent": "Mozilla/5.0",
            "Origin": "https://image-enhancer-snowy.vercel.app",
            "Referer": "https://image-enhancer-snowy.vercel.app/"
        }

        upload_response = requests.post(
            upload_url,
            data=data,
            files=files,
            headers=headers,
            timeout=30
        )

        try:
            upload_json = upload_response.json()
        except:
            return {"error": "Invalid upload response", "raw": upload_response.text}, 500

        if not upload_json.get("data"):
            return {"error": "Upload failed", "response": upload_json}, 500

        code = upload_json["data"].get("code")
        if not code:
            return {"error": "No code received", "response": upload_json}, 500

        # Check status
        status_url = "https://photoai.imglarger.com/api/PhoAi/CheckStatus"

        status_headers = {
            "User-Agent": "Mozilla/5.0",
            "Content-Type": "application/json",
            "Origin": "https://abbasbio.netlify.app/",
            "Referer": "https://abbasbio.netlify.app/"
        }

        for _ in range(MAX_RETRIES):
            payload = {
                "type": "2",
                "code": code
            }

            status_response = requests.post(
                status_url,
                json=payload,
                headers=status_headers,
                timeout=30
            )

            try:
                status_json = status_response.json()
            except:
                return {"error": "Invalid status response", "raw": status_response.text}, 500

            data = status_json.get("data", {})
            status = data.get("status")

            if status == "success":
                urls = data.get("downloadUrls", [])
                if urls:
                    return {
                        "success": True,
                        "image": urls[0],
                        "code": code
                    }, 200

            if status == "failed":
                return {"error": "Enhancement failed"}, 500

            time.sleep(RETRY_DELAY)

        return {"error": "Timeout"}, 408

    except Exception as e:
        return {"error": str(e)}, 500


# ✅ UPDATED ROUTE
@app.route("/enhance", methods=["GET"])
def enhance():
    image_url = request.args.get("url")

    if not image_url:
        return jsonify({
            "error": "Missing 'url' parameter",
            "usage": "/enhance?url=IMAGE_URL"
        }), 400

    if not image_url.startswith(("http://", "https://")):
        return jsonify({"error": "Invalid URL"}), 400

    result, status = enhance_image(image_url)
    return jsonify(result), status


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Running on http://localhost:{port}/enhance?url=IMAGE_URL")
    app.run(host="0.0.0.0", port=port)