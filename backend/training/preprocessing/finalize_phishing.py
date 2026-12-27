#!/usr/bin/env python3
"""Complete Phishing feature engineering, train-only transformers, and validation."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler

ROOT = Path("/Users/pc/Documents/My Projects/CyberAi")
sys.path.insert(0, str(ROOT))

from backend.training.preprocessing.data_profiler import profile_dataframe, sha256_file
from backend.training.preprocessing.email_features import EMAIL_FEATURE_COLUMNS, extract_email_features
from backend.training.preprocessing.url_features import URL_FEATURE_COLUMNS, extract_url_features

OUT_URL = ROOT / "data/phishing/processed/url"
OUT_EMAIL = ROOT / "data/phishing/processed/email"
OUT_FEATS = ROOT / "data/phishing/processed/features"
OUT_TRANS = ROOT / "data/phishing/processed/transformers"
OUT_META = ROOT / "data/phishing/processed/metadata"

for d in (OUT_URL, OUT_EMAIL, OUT_FEATS, OUT_TRANS, OUT_META):
    d.mkdir(parents=True, exist_ok=True)


def finalize_urls():
    print("=== PHISHING URL FEATURE ENGINEERING (24 features) ===", flush=True)
    phi_src = ROOT / "data/phishing/processed/urls/phiusiil_canonical_urls.parquet"
    phi = pd.read_parquet(phi_src)
    feats = pd.DataFrame([extract_url_features(u) for u in phi["URL"]], index=phi.index)
    phi_out = pd.concat([phi[["URL", "url_norm", "host_norm", "label", "original_label", "source", "split"]], feats], axis=1)
    phi_path = OUT_URL / "phiusiil_urls_v1_fe24.parquet"
    phi_out.to_parquet(phi_path, index=False, compression="snappy")

    # Fit train-only StandardScaler on the 24 URL features (preserve unscaled parquet for trees!)
    train_mask = phi_out["split"] == "train"
    scaler_24 = StandardScaler()
    scaler_24.fit(phi_out.loc[train_mask, URL_FEATURE_COLUMNS])
    scaler_24_path = OUT_TRANS / "phiusiil_url_fe24_standard_scaler.joblib"
    joblib.dump(scaler_24, scaler_24_path)

    # Also fit train-only StandardScaler on the 8 core canonical production features
    core_8 = URL_FEATURE_COLUMNS[:8]
    scaler_8 = StandardScaler()
    scaler_8.fit(phi_out.loc[train_mask, core_8])
    scaler_8_path = OUT_TRANS / "phiusiil_url_core8_standard_scaler.joblib"
    joblib.dump(scaler_8, scaler_8_path)

    phi_prof = profile_dataframe(phi_out[URL_FEATURE_COLUMNS])

    # urlset legacy benchmark with identical 24 features
    us_src = ROOT / "data/phishing/processed/urls/urlset_legacy_benchmark.parquet"
    us = pd.read_parquet(us_src)
    us_feats = pd.DataFrame([extract_url_features(u) for u in us["URL"]], index=us.index)
    us_out = pd.concat([us[["URL", "url_norm", "host_norm", "label", "original_label", "source"]], us_feats], axis=1)
    us_path = OUT_URL / "urlset_legacy_2013_fe24.parquet"
    us_out.to_parquet(us_path, index=False, compression="snappy")
    us_prof = profile_dataframe(us_out[URL_FEATURE_COLUMNS])

    # PhishingData.csv — clean column names, drop 'index ', harmonize Result (1->0, -1->1) into separate tabular reference
    pd_src = ROOT / "data/phishing/raw/PhishingData.csv"
    pdf = pd.read_csv(pd_src, low_memory=False)
    pdf.columns = [c.strip() for c in pdf.columns]
    if "index" in pdf.columns:
        pdf = pdf.drop(columns=["index"])
    pdf["original_label"] = pdf["Result"].astype(int)
    pdf["label"] = pdf["original_label"].map({1: 0, -1: 1}).astype(int)
    pdf_feat_cols = [c for c in pdf.columns if c not in ("Result", "original_label", "label")]
    pdf_out_path = OUT_FEATS / "phishing_data_uci_tabular_ref.parquet"
    pdf.to_parquet(pdf_out_path, index=False, compression="snappy")

    return {
        "phiusiil_fe24": {
            "path": str(phi_path.relative_to(ROOT)),
            "sha256": sha256_file(phi_path),
            "size_bytes": phi_path.stat().st_size,
            "rows": int(len(phi_out)),
            "feature_count": len(URL_FEATURE_COLUMNS),
            "features": URL_FEATURE_COLUMNS,
            "profile": {
                "null_total": phi_prof["null_total"],
                "inf_total": phi_prof["inf_total"],
                "constant_features": phi_prof["constant_numeric_columns"],
            },
            "scalers": {
                "fe24_standard_scaler": str(scaler_24_path.relative_to(ROOT)),
                "core8_standard_scaler": str(scaler_8_path.relative_to(ROOT)),
            },
        },
        "urlset_legacy_fe24": {
            "path": str(us_path.relative_to(ROOT)),
            "sha256": sha256_file(us_path),
            "size_bytes": us_path.stat().st_size,
            "rows": int(len(us_out)),
            "feature_count": len(URL_FEATURE_COLUMNS),
            "profile": {
                "null_total": us_prof["null_total"],
                "inf_total": us_prof["inf_total"],
                "constant_features": us_prof["constant_numeric_columns"],
            },
        },
        "phishing_data_uci_tabular_ref": {
            "path": str(pdf_out_path.relative_to(ROOT)),
            "sha256": sha256_file(pdf_out_path),
            "size_bytes": pdf_out_path.stat().st_size,
            "rows": int(len(pdf)),
            "feature_count": len(pdf_feat_cols),
            "label_mapping": {"original_1_legitimate": 0, "original_-1_phishing": 1},
            "class_distribution": {str(k): int(v) for k, v in pdf["label"].value_counts().sort_index().items()},
        },
    }


def finalize_emails():
    print("=== PHISHING/SPAM EMAIL FEATURE ENGINEERING & TRAIN-ONLY TF-IDF ===", flush=True)
    es_src = ROOT / "data/phishing/processed/emails/enron_spam_canonical.parquet"
    es = pd.read_parquet(es_src)
    efeats = pd.DataFrame(
        [extract_email_features(s, b) for s, b in zip(es["subject_clean"], es["message_clean"])],
        index=es.index,
    )
    es_out = pd.concat([es, efeats], axis=1)
    es_path = OUT_EMAIL / "enron_spam_v1_fe9.parquet"
    es_out.to_parquet(es_path, index=False, compression="snappy")

    # Fit TF-IDF STRICTLY on train split (max_features=5000 matching CyberAI models.yaml)
    train_texts = es_out.loc[es_out["split"] == "train", "text"].fillna("")
    tfidf = TfidfVectorizer(max_features=5000, min_df=2, max_df=0.95, sublinear_tf=True)
    tfidf.fit(train_texts)
    tfidf_path = OUT_TRANS / "enron_spam_tfidf_5000_train_only.joblib"
    joblib.dump(tfidf, tfidf_path)

    # Fit train-only StandardScaler on the 9 structural email features
    es_scaler = StandardScaler()
    es_scaler.fit(es_out.loc[es_out["split"] == "train", EMAIL_FEATURE_COLUMNS])
    es_scaler_path = OUT_TRANS / "enron_spam_fe9_standard_scaler.joblib"
    joblib.dump(es_scaler, es_scaler_path)

    prof = profile_dataframe(es_out[EMAIL_FEATURE_COLUMNS])
    return {
        "enron_spam_fe9": {
            "path": str(es_path.relative_to(ROOT)),
            "sha256": sha256_file(es_path),
            "size_bytes": es_path.stat().st_size,
            "rows": int(len(es_out)),
            "structural_feature_count": len(EMAIL_FEATURE_COLUMNS),
            "structural_features": EMAIL_FEATURE_COLUMNS,
            "tfidf_vocab_size": len(tfidf.vocabulary_),
            "transformers": {
                "tfidf_vectorizer": str(tfidf_path.relative_to(ROOT)),
                "fe9_standard_scaler": str(es_scaler_path.relative_to(ROOT)),
            },
            "profile": {
                "null_total": prof["null_total"],
                "inf_total": prof["inf_total"],
                "constant_features": prof["constant_numeric_columns"],
            },
            "label_semantics": "0=ham, 1=spam (1999-2005 Enron-Spam, NOT modern targeted phishing)",
        }
    }


def main():
    url_meta = finalize_urls()
    email_meta = finalize_emails()
    meta = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "software_versions": {
            "python": sys.version.split()[0],
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "urls": url_meta,
        "emails": email_meta,
    }
    meta_path = OUT_META / "phishing_finalization_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2))
    # Also write feature contract
    fc_path = ROOT / "data/dataset_registry/feature_contracts/phishing_url_fe24_contract.json"
    fc_path.write_text(json.dumps({
        "contract_name": "phishing_url_fe24_v1",
        "core_8_production_compatible": URL_FEATURE_COLUMNS[:8],
        "extended_16_lexical_features": URL_FEATURE_COLUMNS[8:],
        "all_24_features_ordered": URL_FEATURE_COLUMNS,
        "canonical_label": {"0": "legitimate", "1": "phishing"},
    }, indent=2))
    print(f"Done. Wrote {meta_path.relative_to(ROOT)} and feature contract.")


if __name__ == "__main__":
    main()
