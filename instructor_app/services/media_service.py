import os
import uuid
import mimetypes
from django.conf import settings
from django.core.files.storage import default_storage

class MediaService:
    MAX_VIDEO_MB = 500
    MAX_DOCUMENT_MB = 50
    MAX_IMAGE_MB = 10
    
    ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.svg'}
    ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mkv', '.mov', '.avi'}
    ALLOWED_DOC_EXTENSIONS = {
        '.pdf', '.ppt', '.pptx', '.doc', '.docx', '.txt',
        '.xls', '.xlsx', '.zip', '.tar', '.gz', '.md',
        '.csv', '.json', '.png', '.jpg', '.jpeg', '.webp', '.svg'
    }
    BLOCKED_EXTENSIONS = {
        '.exe', '.bat', '.cmd', '.sh', '.msi', '.dll', '.js', '.html',
        '.htm', '.php', '.jar', '.vbs', '.py', '.scr', '.bin', '.cgi',
        '.pl', '.wsf', '.cpl', '.com'
    }

    @classmethod
    def validate_uploaded_file(cls, uploaded_file, category='resource'):
        """
        Validates file size, extension, and content type.
        category: 'image', 'video', or 'resource'
        Returns: (is_valid: bool, error_message: str or None)
        """
        if not uploaded_file:
            return False, "No file uploaded."
            
        name = uploaded_file.name or ''
        # Prevent path traversal and dangerous characters
        if '..' in name or '/' in name or '\\' in name or '\x00' in name:
            return False, "Invalid filename or path traversal detected."

        ext = os.path.splitext(name)[1].lower()
        size_bytes = uploaded_file.size
        content_type = (getattr(uploaded_file, 'content_type', '') or '').lower()
        
        # Security: strictly block executable extensions & MIME types
        if ext in cls.BLOCKED_EXTENSIONS:
            return False, f"File type '{ext}' is forbidden for security reasons."

        dangerous_mimes = {
            'application/x-dosexec', 'application/x-msdos-program',
            'application/x-sh', 'application/x-shellscript',
            'application/javascript', 'text/javascript', 'application/x-php',
            'application/x-executable', 'application/x-sharedlib'
        }
        if content_type in dangerous_mimes:
            return False, f"MIME type '{content_type}' is forbidden for security reasons."

        if category == 'image':
            if ext not in cls.ALLOWED_IMAGE_EXTENSIONS:
                return False, f"Invalid image format '{ext}'. Allowed: {', '.join(sorted(cls.ALLOWED_IMAGE_EXTENSIONS))}"
            if size_bytes > cls.MAX_IMAGE_MB * 1024 * 1024:
                return False, f"Image file exceeds maximum limit of {cls.MAX_IMAGE_MB} MB."
            uploaded_file.seek(0)
            header = uploaded_file.read(16)
            uploaded_file.seek(0)
            valid_magic = (
                (ext in ['.jpg', '.jpeg'] and header.startswith(b'\xff\xd8\xff')) or
                (ext == '.png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or
                (ext == '.gif' and header[:6] in (b'GIF87a', b'GIF89a')) or
                (ext == '.webp' and header[:4] == b'RIFF' and header[8:12] == b'WEBP')
            )
            if not valid_magic:
                return False, "Uploaded file is not a valid image."

        elif category == 'video':
            if ext not in cls.ALLOWED_VIDEO_EXTENSIONS:
                return False, f"Invalid video format '{ext}'. Allowed: {', '.join(sorted(cls.ALLOWED_VIDEO_EXTENSIONS))}"
            if size_bytes > cls.MAX_VIDEO_MB * 1024 * 1024:
                return False, f"Video file exceeds maximum limit of {cls.MAX_VIDEO_MB} MB."

        else: # resource
            if ext not in cls.ALLOWED_DOC_EXTENSIONS:
                return False, f"File format '{ext}' is not supported. Allowed formats: PDF, PPT, PPTX, DOC, DOCX, TXT, XLS, XLSX, ZIP, and images."
            if size_bytes > cls.MAX_DOCUMENT_MB * 1024 * 1024:
                return False, f"Resource file exceeds maximum limit of {cls.MAX_DOCUMENT_MB} MB."

        return True, None

    @classmethod
    def handle_chunk_upload(cls, upload_id, chunk_index, total_chunks, chunk_file, original_filename):
        """
        Stores chunks in media/temp_chunks/<upload_id>/ and merges them once all chunks have arrived.
        Returns: (completed: bool, final_relative_path: str or None, error: str or None)
        """
        valid, err = cls.validate_uploaded_file(chunk_file, category='resource')
        if not valid and "forbidden" in (err or "").lower():
            return False, None, err

        temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp_chunks', str(upload_id))
        os.makedirs(temp_dir, exist_ok=True)
        chunk_path = os.path.join(temp_dir, f"chunk_{chunk_index}")
        
        with open(chunk_path, 'wb+') as destination:
            for piece in chunk_file.chunks():
                destination.write(piece)
                
        existing_chunks = [f for f in os.listdir(temp_dir) if f.startswith('chunk_')]
        if len(existing_chunks) >= total_chunks:
            ext = os.path.splitext(original_filename)[1].lower()
            merged_filename = f"{uuid.uuid4().hex}{ext}"
            merged_relative_path = os.path.join('lesson_resources', merged_filename)
            merged_full_path = os.path.join(settings.MEDIA_ROOT, merged_relative_path)
            os.makedirs(os.path.dirname(merged_full_path), exist_ok=True)
            
            with open(merged_full_path, 'wb') as outfile:
                for i in range(total_chunks):
                    part_file = os.path.join(temp_dir, f"chunk_{i}")
                    if os.path.exists(part_file):
                        with open(part_file, 'rb') as infile:
                            outfile.write(infile.read())
                        try:
                            os.remove(part_file)
                        except Exception:
                            pass
            
            try:
                os.rmdir(temp_dir)
            except Exception:
                pass
                
            return True, merged_relative_path, None
            
        return False, None, None
