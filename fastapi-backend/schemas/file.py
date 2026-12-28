# schemas/file.py
from pydantic import BaseModel, Field
from typing import Optional


class FileUploadResponse(BaseModel):
    """文件上传响应"""

    original_filename: str = Field(alias="originalFilename")
    relative_path: str = Field(alias="filePath")
    file_url: str = Field(alias="fileUrl")
    file_size: int = Field(alias="size")
    content_type: Optional[str] = Field(default=None, alias="contentType")
