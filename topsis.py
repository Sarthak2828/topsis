import sys
import os
import pandas as pd
import numpy as np

if len(sys.argv) != 5:
    print("Usage: python topsis.py <inputFileName> <weights> <impacts> <resultFileName>")
    sys.exit(1)

input_file = sys.argv[1]
weights_input = sys.argv[2]
impacts_input = sys.argv[3]
output_file = sys.argv[4]

if not os.path.isfile(input_file):
    print("File not Found")
    sys.exit(1)

try:
    df = pd.read_csv(input_file)
except Exception:
    print("Error while reading file")
    sys.exit(1)

if df.shape[1] < 3:
    print("Input file must contain three or more columns")
    sys.exit(1)

weights = weights_input.split(",")
impacts = impacts_input.split(",")

try:
    matrix = df.iloc[:, 1:].values.astype(float)
except Exception:
    print("From 2nd to last columns must contain numeric values only")
    sys.exit(1)

criteria_count = df.shape[1] - 1

if len(weights) != criteria_count or len(impacts) != criteria_count:
    print("Number of weights, impacts and columns must be the same")
    sys.exit(1)

for sign in impacts:
    if sign not in ["+", "-"]:
        print("Impacts must be either + or -")
        sys.exit(1)

try:
    weights = [float(w) for w in weights]
except Exception:
    print("Weights must be numeric")
    sys.exit(1)

normalised = matrix / np.sqrt((matrix ** 2).sum(axis=0))
weighted_matrix = normalised * weights

best = []
worst = []

for i in range(criteria_count):
    column = weighted_matrix[:, i]
    if impacts[i] == "+":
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

df.to_csv(output_file, index=False)
