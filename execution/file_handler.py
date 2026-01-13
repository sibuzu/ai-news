import os
import hashlib
import shutil
from datetime import datetime
from pathlib import Path
try:
    import pypdf
except ImportError:
    pypdf = None
try:
    from docx import Document
except ImportError:
    Document = None
try:
    from pptx import Presentation
except ImportError:
    Presentation = None

class FileHandler:
    def __init__(self, base_dir="data_archive"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def calculate_hash(self, file_path):
        """Calculate SHA256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def organize_file(self, file_path, source="uploaded", original_title=None):
        """
        Organize file into date-based directory:
        Format: YYYY-MM-DD_Source_Title.ext
        Returns: (new_path, file_hash)
        """
        file_path = Path(file_path)
        if not file_path.exists():
            print(f"File not found: {file_path}")
            return None, None

        file_hash = self.calculate_hash(file_path)
        
        today = datetime.now().strftime("%Y-%m-%d")
        dest_dir = self.base_dir / today
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        title = original_title or file_path.stem
        # Sanitize title
        safe_title = "".join([c for c in title if c.isalnum() or c in " -_"]).strip()
        
        new_filename = f"{today}_{source}_{safe_title}{file_path.suffix}"
        dest_path = dest_dir / new_filename
        
        # Avoid overwriting if same filename exists (though hash check should deter duplicates logic upstream)
        if dest_path.exists():
            timestamp = int(datetime.now().timestamp())
            new_filename = f"{today}_{source}_{safe_title}_{timestamp}{file_path.suffix}"
            dest_path = dest_dir / new_filename

        try:
            shutil.copy2(str(file_path), str(dest_path)) # copy2 preserves metadata
            return str(dest_path), file_hash
        except Exception as e:
            print(f"Error moving file: {e}")
            return None, None

    def extract_text(self, file_path):
        """Extract text content from PDF, DOCX, or PPTX."""
        path = Path(file_path)
        suffix = path.suffix.lower()
        
        if suffix == ".pdf":
            return self._extract_from_pdf(path)
        elif suffix == ".docx":
            return self._extract_from_docx(path)
        elif suffix == ".pptx":
            return self._extract_from_pptx(path)
        else:
            print(f"Unsupported file type for text extraction: {suffix}")
            return ""

    def _extract_from_pdf(self, path):
        if not pypdf:
            print("pypdf not installed.")
            return ""
        text = ""
        try:
            reader = pypdf.PdfReader(path)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        except Exception as e:
            print(f"Error reading PDF: {e}")
        return text

    def _extract_from_docx(self, path):
        if not Document:
            print("python-docx not installed.")
            return ""
        text = ""
        try:
            doc = Document(path)
            for para in doc.paragraphs:
                text += para.text + "\n"
        except Exception as e:
            print(f"Error reading DOCX: {e}")
        return text

    def _extract_from_pptx(self, path):
        if not Presentation:
            print("python-pptx not installed.")
            return ""
        text = ""
        try:
            prs = Presentation(path)
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
        except Exception as e:
            print(f"Error reading PPTX: {e}")
        return text

if __name__ == "__main__":
    fh = FileHandler()
    print("FileHandler initialized. Base dir:", fh.base_dir)
