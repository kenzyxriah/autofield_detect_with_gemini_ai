from fastapi import APIRouter, HTTPException, Query
from typing import Annotated
import sys

sys.path.append(r'C:\Users\Admin\Documents\flowmono')

router = APIRouter()

import logging, requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from autotag.processing import all_process

from pydantic import BaseModel, Field, field_validator


class Control(BaseModel):
    type: str
    box_2d: list[int] = Field(
        ..., 
        description="Must be either empty or contain exactly 4 integers"
    )

    @field_validator('box_2d')
    def check_box_2d_length(cls, v):
        if len(v) != 0 and len(v) != 4:
            raise ValueError('box_2d must be either empty or have exactly 4 items')
        return v

class PageDimension(BaseModel):
    width: int
    height: int

class ResponseItem(BaseModel):
    pageDimension: PageDimension
    controls: list[Control]

class Response(BaseModel):
    items: list[ResponseItem]
    

@router.post("/es-sign/autotag-fields", response_model= Response)
async def autotag(url: Annotated[str, Query(..., description="The URL to downloadable file")]):
    try:
        r = requests.get(url, stream=True)
        
        r.raise_for_status()
        
        buffer = bytearray()
        for chunk in r.iter_content(chunk_size=1024):
            if chunk:
                buffer.extend(chunk)
                
        data: bytes = bytes(buffer)
        
        
        logger.info("Fetched file data", extra={"data_size": len(data)})
        
        return await all_process(data)

    except requests.exceptions.RequestException as e:
        logger.error(f"🚨 Request failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
    
    except requests.exceptions.Timeout as e:
        logger.error("Request timed out")
        raise HTTPException(status_code=408, detail="Request timed out")
    
    except Exception as e:
        logger.error(f"General Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    