from pypdf import PdfReader

# define pdf to text converter
def pdf_text(file):
    reader = PdfReader(file)
    resumeText = ""

    for page in reader.pages:
        resumeText += page.extract_text() or ""

    return resumeText