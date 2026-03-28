import argparse
import pandas as pd
import numpy as np
import yaml
import json
import logging
import time


# ---------------- CLI ----------------
def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)

    return parser.parse_args()


# ---------------- LOGGER ----------------
def setup_logger(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


# ---------------- CONFIG ----------------
def load_config(config_path):
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        raise ValueError("Config file not found")
    except Exception:
        raise ValueError("Invalid YAML format")

    required_keys = ["seed", "window", "version"]

    for key in required_keys:
        if key not in config:
            raise ValueError(f"Missing config key: {key}")

    return config


# ---------------- DATA ----------------
def load_data(input_path):
    try:
        # Read raw file
        df = pd.read_csv(input_path, header=None)

        # If everything is in one column → split it
        if df.shape[1] == 1:
            df = df[0].str.split(",", expand=True)

        # 🔥 FIX: first row is actual header
        df.columns = df.iloc[0]
        df = df[1:]

    except FileNotFoundError:
        raise ValueError("Input file not found")
    except Exception as e:
        raise ValueError(f"Invalid CSV format: {str(e)}")

    if df.empty:
        raise ValueError("CSV file is empty")

    # Clean column names
    df.columns = df.columns.str.strip().str.lower()

    print("Columns after cleaning:", df.columns)

    if "close" not in df.columns:
        raise ValueError(f"Missing required column: close. Found columns: {list(df.columns)}")

    # Convert numeric columns
    df["close"] = pd.to_numeric(df["close"], errors="coerce")

    return df

# ---------------- MAIN ----------------
def main():
    args = parse_args()
    start_time = time.time()

    setup_logger(args.log_file)
    logging.info("Job started")

    try:
        # Load config
        config = load_config(args.config)
        logging.info(f"Config loaded: {config}")

        np.random.seed(config["seed"])

        # Load data
        df = load_data(args.input)
        logging.info(f"Rows loaded: {len(df)}")

        # ---------------- PROCESSING ----------------
        window = config["window"]

        df["rolling_mean"] = df["close"].rolling(window).mean()

        # drop NaN rows
        df = df.dropna()

        # signal generation
        df["signal"] = (df["close"] > df["rolling_mean"]).astype(int)

        # ---------------- METRICS ----------------
        signal_rate = df["signal"].mean()
        latency = int((time.time() - start_time) * 1000)

        output = {
            "version": config["version"],
            "rows_processed": len(df),
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency,
            "seed": config["seed"],
            "status": "success"
        }

        logging.info(f"Metrics: {output}")

    except Exception as e:
        output = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }

        logging.error(str(e))

    # ---------------- OUTPUT ----------------
    with open(args.output, "w") as f:
        json.dump(output, f, indent=2)

    print(json.dumps(output, indent=2))
    logging.info("Job finished")


# ---------------- RUN ----------------
if __name__ == "__main__":
    main()