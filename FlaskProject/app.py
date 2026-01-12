from flask import Flask, render_template, request, send_file
import qrcode
from qrcode.constants import ERROR_CORRECT_M
from io import BytesIO
from base64 import b64encode

app = Flask(__name__)

MAX_INPUT_LEN = 2048  # prevent silly-long submissions


def build_qr_png_bytes(payload: str) -> bytes:
    """Generate a QR code PNG in memory and return raw PNG bytes."""
    qr = qrcode.QRCode(
        version=None,                # auto-fit
        error_correction=ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


@app.route("/", methods=["GET", "POST"])
def home():
    qr_data_uri = None
    error = None
    input_value = ""

    if request.method == "POST":
        input_value = (request.form.get("link") or "").strip()

        if not input_value:
            error = "Please enter a URL or text to generate a QR code."
        elif len(input_value) > MAX_INPUT_LEN:
            error = f"Input is too long (max {MAX_INPUT_LEN} characters)."
        else:
            try:
                png_bytes = build_qr_png_bytes(input_value)
                qr_data_uri = "data:image/png;base64," + b64encode(png_bytes).decode("ascii")
            except Exception:
                # keep this generic in a student project; don't leak internals
                error = "Something went wrong generating the QR code. Please try again."

    return render_template(
        "index.html",
        data=qr_data_uri,
        error=error,
        input_value=input_value,
    )


@app.route("/download", methods=["POST"])
def download():
    payload = (request.form.get("link") or "").strip()

    if not payload:
        # If they hit download without a payload, just bounce them back.
        return render_template(
            "index.html",
            data=None,
            error="Nothing to download — please generate a QR code first.",
            input_value="",
        )

    if len(payload) > MAX_INPUT_LEN:
        return render_template(
            "index.html",
            data=None,
            error=f"Input is too long (max {MAX_INPUT_LEN} characters).",
            input_value=payload[:MAX_INPUT_LEN],
        )

    png_bytes = build_qr_png_bytes(payload)
    return send_file(
        BytesIO(png_bytes),
        mimetype="image/png",
        as_attachment=True,
        download_name="qr_code.png",
    )


if __name__ == "__main__":
    app.run()
