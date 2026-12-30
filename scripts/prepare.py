"""Turn the two downloads into small JSON-lines files, one company per line.

data/sdn.xml       -> data/sdn.jsonl      (companies only, no people)
data/gleif.csv.zip -> data/gleif/*.jsonl  (8 parts, read as a stream)
"""

import csv
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from samefirm.countries import code  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
PARTS = 8
ADDRESSES = ["Entity.LegalAddress", "Entity.HeadquartersAddress", "Entity.OtherAddresses.OtherAddress.1",
             "Entity.OtherAddresses.OtherAddress.2", "Entity.TransliteratedOtherAddresses.TransliteratedOtherAddress.1"]


def sdn() -> None:
    root = ET.parse(DATA / "sdn.xml").getroot()
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    count = 0
    with (DATA / "sdn.jsonl").open("w") as out:
        for e in root.iter("sdnEntry"):
            if e.findtext("sdnType") != "Entity":
                continue
            names = [e.findtext("lastName")] + [a.findtext("lastName") for a in e.iter("aka")]
            places = [{"line": " ".join(filter(None, (a.findtext(f"address{i}") for i in (1, 2, 3)))),
                       "city": a.findtext("city") or "", "postcode": a.findtext("postalCode") or "",
                       "country": code(a.findtext("country"))} for a in e.iter("address")]
            ids = [[i.findtext("idType"), i.findtext("idNumber") or "", code(i.findtext("idCountry"))] for i in e.iter("id")]
            out.write(json.dumps({"id": e.findtext("uid"), "names": list(dict.fromkeys(filter(None, names))),
                                  "addresses": places, "ids": ids}, ensure_ascii=False) + "\n")
            count += 1
    print(count, "companies and other bodies; list dated", root.findtext("publshInformation/Publish_Date"))


def gleif() -> None:
    (DATA / "gleif").mkdir(exist_ok=True)
    outs = [(DATA / f"gleif/{i}.jsonl").open("w") for i in range(PARTS)]
    with zipfile.ZipFile(DATA / "gleif.csv.zip") as z:
        rows = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8", newline=""))
        at = {c: i for i, c in enumerate(next(rows))}
        names = [at["Entity.LegalName"]] + [at[f"Entity.OtherEntityNames.OtherEntityName.{i}"] for i in range(1, 6)] + [
            at[f"Entity.TransliteratedOtherEntityNames.TransliteratedOtherEntityName.{i}"] for i in range(1, 6)]
        lines = [[at[f"{a}.{f}"] for f in ("FirstAddressLine", "AddressNumber", "AdditionalAddressLine.1")] for a in ADDRESSES]
        rest = [[at[f"{a}.{f}"] for f in ("City", "PostalCode", "Country")] for a in ADDRESSES]
        regs = [(at["Entity.RegistrationAuthority.RegistrationAuthorityID"], at["Entity.RegistrationAuthority.RegistrationAuthorityEntityID"]),
                (at["Registration.ValidationAuthority.ValidationAuthorityID"], at["Registration.ValidationAuthority.ValidationAuthorityEntityID"])]
        home = at["Entity.LegalJurisdiction"]
        n = 0
        for n, r in enumerate(rows, 1):
            places = []
            for text, (city, post, country) in zip(lines, rest):
                if r[country]:
                    place = {"line": " ".join(r[i] for i in text if r[i]), "city": r[city], "postcode": r[post], "country": r[country]}
                    if place not in places:
                        places.append(place)
            ids = list(dict.fromkeys((r[a], r[b]) for a, b in regs if r[b]))
            outs[n % PARTS].write(json.dumps({
                "id": r[0], "names": list(dict.fromkeys(r[i] for i in names if r[i])), "addresses": places,
                "ids": [[a, b, r[home][:2]] for a, b in ids]}, ensure_ascii=False) + "\n")
    for f in outs:
        f.close()
    print(n, "GLEIF records")


if __name__ == "__main__":
    sdn()
    gleif()
