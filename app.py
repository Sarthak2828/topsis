from flask import Flask, render_template, request
import pandas as pd
import numpy as np
import os
import re
import tempfile
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders

app = Flask(__name__)
UPLOAD_FOLDER = tempfile.gettempdir()

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "sarthakgaba28@gmail.com"
SENDER_PASSWORD = "oqyd hyth bkym pihq"


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def send_email_with_attachment(recipient_email, file_path):
    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = recipient_email
    msg['Subject'] = "TOPSIS Analysis Result"

    body = "Dear User,\n\nPlease find attached your TOPSIS analysis result.\n\nBest regards,\nTOPSIS Calculator"
    msg.attach(MIMEText(body, 'plain'))

    with open(file_path, 'rb') as attachment:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(attachment.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename=result.csv')
        msg.attach(part)

    server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
    server.starttls()
    server.login(SENDER_EMAIL, SENDER_PASSWORD)
    server.send_message(msg)
    server.quit()


def run_topsis(input_file, weights, impacts):
    df = pd.read_csv(input_file)

    if df.shape[1] < 3:
        raise ValueError("Input file must contain three or more columns")

    weights_list = [float(w.strip()) for w in weights.split(",")]
    impacts_list = [i.strip() for i in impacts.split(",")]

    matrix = df.iloc[:, 1:].values.astype(float)
    criteria_count = df.shape[1] - 1

    if len(weights_list) != criteria_count or len(impacts_list) != criteria_count:
        raise ValueError("Number of weights and impacts must match the number of criteria")

    for sign in impacts_list:
        if sign not in ["+", "-"]:
            raise ValueError("Impacts must be either + or -")

    normalised = matrix / np.sqrt((matrix ** 2).sum(axis=0))
    weighted_matrix = normalised * weights_list

    best = []
    worst = []

    for i in range(criteria_count):
        column = weighted_matrix[:, i]
        if impacts_list[i] == "+":
            best.append(column.max())
            worst.append(column.min())
        else:
            best.append(column.min())
            worst.append(column.max())

    best = np.array(best)
    worst = np.array(worst)

    distance_best = np.sqrt(((weighted_matrix - best) ** 2).sum(axis=1))
    distance_worst = np.sqrt(((weighted_matrix - worst) ** 2).sum(axis=1))

    topsis_score = distance_worst / (distance_best + distance_worst)

    df["Topsis Score"] = topsis_score
    df["Rank"] = df["Topsis Score"].rank(ascending=False).astype(int)

    return df


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('index.html', error="No file uploaded", success=None)

        file = request.files['file']
        weights = request.form.get('weights', '')
        impacts = request.form.get('impacts', '')
        email = request.form.get('email', '')

        if file.filename == '':
            return render_template('index.html', error="No file selected", success=None)

        if not weights or not impacts:
            return render_template('index.html', error="Weights and impacts are required", success=None)

        if not validate_email(email):
            return render_template('index.html', error="Invalid email format", success=None)

        try:
            input_path = os.path.join(UPLOAD_FOLDER, 'input_temp.csv')
            output_path = os.path.join(UPLOAD_FOLDER, 'result.csv')
            file.save(input_path)

            result_df = run_topsis(input_path, weights, impacts)
            result_df.to_csv(output_path, index=False)

            send_email_with_attachment(email, output_path)

            return render_template('index.html', error=None, success=f"Result sent successfully to {email}!")

        except Exception as e:
            return render_template('index.html', error=str(e), success=None)

    return render_template('index.html', error=None, success=None)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
