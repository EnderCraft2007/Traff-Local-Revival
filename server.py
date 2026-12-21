from flask import Flask, request, Response

app = Flask(__name__)

@app.route("/data_gateway.php", methods=["GET", "POST", "OPTIONS"])
def gateway():
    print("\n=== TRAFF REQUEST ===")
    print("Method:", request.method)
    print("Form:", dict(request.form))
    print("Raw:", request.get_data(as_text=True))
    return Response("OK", mimetype="text/plain")

app.run(host="127.0.0.1", port=5000)