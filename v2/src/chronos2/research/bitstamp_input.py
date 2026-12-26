"""Stage the seven B21 cuts in the ignored Oceanus store."""

from hashlib import sha256
from pathlib import Path

from chronos2.oceanus.loaders.bitstamp_minute import load_bitstamp_minute

ROOT = Path(__file__).resolve().parents[4] / "data" / "b21"
INBOX = Path("/var/lib/chronos-codex/inbox/bitstamp-812b245")
PINS = {
    2020: "1e8febc4ba08ee0a15d96ee125340a0d9f58de419c91020d335d43ab6560aeb4",
    2021: "f2f3984d8f573ce3ce23285336ed86b031932f2d078729843a74d7060e3edf9b",
    2022: "4b1d1c680fa12580b30a04aad95472a67647263700dba11ae79b41eaed3babab",
    2023: "678817164493526e3b85365596e0d897eea7a4a02204a7861bc574560248b681",
    2024: "db1800cb417c79575feb9ad4db4bf6d22680fb46b910a8dd12b6d0a3a22b0423",
    2025: "6ccb235d114a284f984777e658050f5aa31b6c7dfb9e40576779a4140da0d6dd",
    2026: "cbd65caacef8c883791a6e26b6814828ce57a4c5e280eb6501eb391cb402ad39",
}


def stage() -> None:
    for year, expected in PINS.items():
        path = INBOX / f"bitstamp_btcusd_1min_{year}.csv"
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Bitstamp SHA-256 mismatch for {year}")
        loaded = load_bitstamp_minute(path, root=ROOT)
        if loaded.sha256 != expected:
            raise ValueError(f"Bitstamp file changed during load for {year}")
        print("Bitstamp, not Kraken", year, loaded.rows, loaded.sha256)


if __name__ == "__main__":
    stage()
