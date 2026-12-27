import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
FEATURES = [
    "vib_rms",
    "vib_peak",
    "crest_factor",
    "n_impulses",
    "sound_energy",
    "dur_above_thresh",
]
N_CLASSES = 3
CLASS_NAMES = ["normal", "frappe", "effraction"]


def gini(y):
    if len(y) == 0:
        return 0.0
    counts = np.bincount(y, minlength=N_CLASSES)
    probs = counts / len(y)
    return 1.0 - float(np.sum(probs ** 2))


def best_split(X, y, feature_indices):
    best_gain = 0.0
    best_feat = None
    best_thresh = None
    parent_gini = gini(y)
    n = len(y)
    for fi in feature_indices:
        vals = X[:, fi]
        uniq = np.unique(vals)
        if len(uniq) < 2:
            continue
        if len(uniq) > 32:
            thresholds = np.quantile(vals, np.linspace(0.05, 0.95, 24))
        else:
            thresholds = 0.5 * (uniq[:-1] + uniq[1:])
        for th in thresholds:
            left_mask = vals <= th
            n_l = int(np.sum(left_mask))
            n_r = n - n_l
            if n_l < 2 or n_r < 2:
                continue
            g = (n_l / n) * gini(y[left_mask]) + (n_r / n) * gini(y[~left_mask])
            gain = parent_gini - g
            if gain > best_gain:
                best_gain = gain
                best_feat = int(fi)
                best_thresh = float(th)
    return best_feat, best_thresh, best_gain


def build_tree(X, y, max_depth, rng, max_features=None, depth=0):
    counts = np.bincount(y, minlength=N_CLASSES)
    pred = int(np.argmax(counts))
    if depth >= max_depth or len(np.unique(y)) == 1 or len(y) < 4:
        return {"leaf": True, "pred": pred}

    n_feats = X.shape[1]
    if max_features is None or max_features >= n_feats:
        feat_idx = np.arange(n_feats)
    else:
        feat_idx = rng.choice(n_feats, size=max_features, replace=False)

    fi, th, gain = best_split(X, y, feat_idx)
    if fi is None or gain <= 1e-6:
        return {"leaf": True, "pred": pred}

    left_mask = X[:, fi] <= th
    return {
        "leaf": False,
        "feat": fi,
        "thresh": th,
        "left": build_tree(X[left_mask], y[left_mask], max_depth, rng, max_features, depth + 1),
        "right": build_tree(X[~left_mask], y[~left_mask], max_depth, rng, max_features, depth + 1),
    }


def predict_tree_one(node, x):
    while not node["leaf"]:
        if x[node["feat"]] <= node["thresh"]:
            node = node["left"]
        else:
            node = node["right"]
    return node["pred"]


def predict_tree(node, X):
    return np.array([predict_tree_one(node, x) for x in X], dtype=int)


def build_forest(X, y, n_estimators, max_depth, seed=SEED):
    rng = np.random.default_rng(seed)
    n = len(y)
    max_features = max(2, int(np.sqrt(X.shape[1])))
    trees = []
    for _ in range(n_estimators):
        idx = rng.integers(0, n, size=n)
        trees.append(build_tree(X[idx], y[idx], max_depth, rng, max_features=max_features))
    return trees


def predict_forest(trees, X):
    votes = np.zeros((len(X), N_CLASSES), dtype=int)
    for t in trees:
        preds = predict_tree(t, X)
        for i, p in enumerate(preds):
            votes[i, p] += 1
    return np.argmax(votes, axis=1)


def evaluate(y_true, y_pred):
    cm = np.zeros((N_CLASSES, N_CLASSES), dtype=int)
    for yt, yp in zip(y_true, y_pred):
        cm[int(yt), int(yp)] += 1

    per_class = {}
    f1_list = []
    prec_list = []
    rec_list = []
    for c in range(N_CLASSES):
        tp = int(cm[c, c])
        fp = int(np.sum(cm[:, c]) - tp)
        fn = int(np.sum(cm[c, :]) - tp)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        prec_list.append(prec)
        rec_list.append(rec)
        f1_list.append(f1)
        per_class[CLASS_NAMES[c]] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    normal_total = int(np.sum(cm[0, :]))
    false_alarms = int(cm[0, 1] + cm[0, 2])
    far = false_alarms / normal_total if normal_total > 0 else 0.0
    acc = float(np.trace(cm) / np.sum(cm))
    return {
        "accuracy": round(acc, 4),
        "precision_macro": round(float(np.mean(prec_list)), 4),
        "recall_macro": round(float(np.mean(rec_list)), 4),
        "f1_macro": round(float(np.mean(f1_list)), 4),
        "false_alarm_rate": round(far, 4),
        "confusion_matrix": cm.tolist(),
        "per_class": per_class,
    }


def tree_to_c(node, indent=2):
    pad = " " * indent
    if node["leaf"]:
        return f"{pad}return {node['pred']};\n"
    fi = node["feat"]
    th = f"{node['thresh']:.6f}f"
    s = f"{pad}if (x[{fi}] <= {th}) {{\n"
    s += tree_to_c(node["left"], indent + 2)
    s += f"{pad}}} else {{\n"
    s += tree_to_c(node["right"], indent + 2)
    s += f"{pad}}}\n"
    return s


def export_forest_h(trees, mean, std, out_path):
    mean_str = ", ".join(f"{float(v):.6f}f" for v in mean)
    std_str = ", ".join(f"{float(v):.6f}f" for v in std)

    lines = [
        "#ifndef LUMIGUARD_MODEL_RF_H",
        "#define LUMIGUARD_MODEL_RF_H",
        "",
        f"#define RF_N_FEATURES {len(FEATURES)}",
        f"#define RF_N_CLASSES {N_CLASSES}",
        f"#define RF_N_TREES {len(trees)}",
        "",
        f"static const float RF_MEAN[RF_N_FEATURES] = {{{mean_str}}};",
        f"static const float RF_STD[RF_N_FEATURES] = {{{std_str}}};",
        "",
    ]

    for i, t in enumerate(trees):
        lines.append(f"static inline int rf_tree_{i}(const float x[RF_N_FEATURES]) {{")
        lines.append(tree_to_c(t, indent=2).rstrip("\n"))
        lines.append("}")
        lines.append("")

    lines.extend([
        "static inline int rf_predict_raw(const float raw[RF_N_FEATURES]) {",
        "  float x[RF_N_FEATURES];",
        "  for (int i = 0; i < RF_N_FEATURES; i++) {",
        "    x[i] = (raw[i] - RF_MEAN[i]) / RF_STD[i];",
        "  }",
        "  int votes[RF_N_CLASSES] = {0, 0, 0};",
    ])
    for i in range(len(trees)):
        lines.append(f"  votes[rf_tree_{i}(x)]++;")
    lines.extend([
        "  int best = 0;",
        "  for (int c = 1; c < RF_N_CLASSES; c++) {",
        "    if (votes[c] > votes[best]) best = c;",
        "  }",
        "  return best;",
        "}",
        "",
        "#endif",
        "",
    ])

    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "04_Donnees" / "processed" / "dataset_lumiguard.csv"
MODEL_H = ROOT / "05_IA" / "models" / "model_rf.h"
METRICS = ROOT / "06_Mesures" / "resultats" / "metrics_wp6.json"
VECTORS = ROOT / "05_IA" / "tests" / "test_vectors.json"


def main():
    df = pd.read_csv(CSV)
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "val"]
    te = df[df["split"] == "test"]

    X_tr_raw = tr[FEATURES].to_numpy(dtype=float)
    y_tr = tr["label"].to_numpy(dtype=int)
    X_va_raw = va[FEATURES].to_numpy(dtype=float)
    y_va = va["label"].to_numpy(dtype=int)
    X_te_raw = te[FEATURES].to_numpy(dtype=float)
    y_te = te["label"].to_numpy(dtype=int)

    mean = X_tr_raw.mean(axis=0)
    std = X_tr_raw.std(axis=0)
    std = np.where(std < 1e-6, 1.0, std)

    X_tr = (X_tr_raw - mean) / std
    X_va = (X_va_raw - mean) / std
    X_te = (X_te_raw - mean) / std

    rng_dt = np.random.default_rng(SEED)
    dt_ref = build_tree(X_tr, y_tr, max_depth=5, rng=rng_dt)
    res_dt = evaluate(y_te, predict_tree(dt_ref, X_te))

    rf_cloud = build_forest(X_tr, y_tr, n_estimators=50, max_depth=10, seed=SEED)
    res_rf_cloud = evaluate(y_te, predict_forest(rf_cloud, X_te))

    rf_edge = build_forest(X_tr, y_tr, n_estimators=8, max_depth=6, seed=SEED)
    y_pred_edge = predict_forest(rf_edge, X_te)
    res_rf_edge = evaluate(y_te, y_pred_edge)

    MODEL_H.parent.mkdir(parents=True, exist_ok=True)
    export_forest_h(rf_edge, mean, std, MODEL_H)
    header_bytes = MODEL_H.stat().st_size

    f1_loss = round(res_rf_cloud["f1_macro"] - res_rf_edge["f1_macro"], 4)

    metrics = {
        "dataset": {
            "total": int(len(df)),
            "train": int(len(tr)),
            "val": int(len(va)),
            "test": int(len(te)),
            "features": FEATURES,
            "seed": SEED,
        },
        "dt_ref_depth5": res_dt,
        "rf_cloud_50x10": res_rf_cloud,
        "rf_edge_8x6": res_rf_edge,
        "compression": {
            "f1_loss": f1_loss,
            "header_bytes": int(header_bytes),
            "header_kb": round(header_bytes / 1024.0, 2),
        },
    }
    METRICS.parent.mkdir(parents=True, exist_ok=True)
    METRICS.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    rng_vec = np.random.default_rng(SEED)
    vec_idx = []
    for c in range(N_CLASSES):
        c_idx = np.where(y_te == c)[0]
        vec_idx.extend(rng_vec.choice(c_idx, size=5, replace=False).tolist())
    vectors = [
        {
            "raw": [round(float(v), 5) for v in X_te_raw[i]],
            "true_label": int(y_te[i]),
            "pred_label": int(y_pred_edge[i]),
        }
        for i in vec_idx
    ]
    VECTORS.parent.mkdir(parents=True, exist_ok=True)
    VECTORS.write_text(json.dumps(vectors, indent=2), encoding="utf-8")

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()