from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.core.database import get_db
from app.models.database import Dataset, DataStorage

router = APIRouter()

@router.get("/summary/{dataset_id}")
async def get_dataset_summary(dataset_id: str, db: Session = Depends(get_db)):
    """Get comprehensive dataset summary"""
    
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    data_storage = db.query(DataStorage).filter(DataStorage.dataset_id == dataset_id).first()
    if not data_storage:
        raise HTTPException(status_code=404, detail="Dataset data not found")
    
    metadata = data_storage.data
    
    return {
        "dataset_info": {
            "id": str(dataset.id),
            "sheet_name": dataset.sheet_name,
            "row_count": dataset.row_count,
            "column_count": len(dataset.columns),
            "data_quality_score": dataset.data_quality_score,
            "created_at": dataset.created_at
        },
        "columns": metadata.get("columns", []),
        "data_types": metadata.get("data_types", {}),
        "column_statistics": metadata.get("column_stats", {}),
        "quality_metrics": {
            "completeness": dataset.data_quality_score,
            "null_counts": metadata.get("null_counts", {}),
            "data_type_consistency": "Good"  # Could be calculated
        },
        "sample_data": metadata.get("sample_data", [])
    }