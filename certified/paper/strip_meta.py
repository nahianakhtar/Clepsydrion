"""Remove the PDF Info dictionary and any XMP stream; verify afterwards."""
import sys
from pypdf import PdfReader, PdfWriter
for p in sys.argv[1:]:
    w = PdfWriter(clone_from=PdfReader(p))
    w.metadata = None
    if "/Metadata" in w._root_object: del w._root_object["/Metadata"]
    with open(p, "wb") as f: w.write(f)
    r = PdfReader(p)
    print(p, "info:", r.trailer.get("/Info"), "xmp:", "/Metadata" in r.trailer["/Root"])
