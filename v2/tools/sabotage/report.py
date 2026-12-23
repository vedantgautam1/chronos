"""Record the full draw and the findings separately."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def report(output, seed, sample):
    survivors = [row for row in sample if row["outcome"] == "survived"]
    tried = len(sample)
    caught = tried - len(survivors)
    score = caught / tried if tried else 0
    data = {"seed": seed, "tried": tried, "caught": caught, "survived": len(survivors),
            "score": score, "sample": sample, "survivors": survivors}
    output.mkdir(parents=True, exist_ok=True)
    # Replace the directory entry without writing through an existing link.
    with NamedTemporaryFile(mode="w", dir=output, delete=False) as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
    Path(stream.name).replace(output / "survivors.json")
    print(f"Seed {seed} · tried {tried} · caught {caught} · survived {len(survivors)} · score {score:.2%}")
