from fastapi import APIRouter, File, UploadFile, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import uuid
from typing import List

from app.core.database import get_db
from app.core.config import settings
from app.models.database import FileRecord, Dataset, DataStorage
from app.models.schemas import FileUploadResponse, DataPreviewResponse
from app.services.file_processor import FileProcessor
from app.services.ai_agent import AIAnalysisService

router = APIRouter()

file_processor = FileProcessor(settings.upload_dir)
ai_service = AIAnalysisService(settings.openai_api_key)

@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process Excel file"""
    
    # Validate file type
    if not file.filename.lower().endswith(('.xlsx', '.xls', '.csv')):
        raise HTTPException(
            status_code=400,
            detail="Only Excel (.xlsx, .xls) and CSV files are supported"
        )
    
    # Validate file size
    file_size = 0
    content = await file.read()
    file_size = len(content)
    await file.seek(0)  # Reset file pointer
    
    if file_size > settings.max_file_size:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds maximum allowed size of {settings.max_file_size} bytes"
        )
    
    try:
        # Save file to disk
        file_path = await file_processor.save_uploaded_file(file)
        
        # Create file record
        file_record = FileRecord(
            filename=f"{uuid.uuid4()}_{file.filename}",
            original_name=file.filename,
            file_size=file_size,
            file_path=file_path,
            processing_status="pending"
        )
        
        db.add(file_record)
        db.commit()
        db.refresh(file_record)
        
        # Process file in background
        background_tasks.add_task(
            process_file_background,
            str(file_record.id),
            file_path,
            db
        )
        
        return FileUploadResponse(
            file_id=str(file_record.id),
            filename=file.filename,
            status="processing",
            message="File uploaded successfully. Processing in background."
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")

def process_file_background(file_id: str, file_path: str, db: Session):
    """Background task to process the uploaded file"""
    try:
        # Update status to processing
        file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
        if not file_record:
            return
        
        file_record.processing_status = "processing"
        db.commit()
        
        # Process the Excel file
        result = file_processor.process_excel_file(file_path)
        
        if not result['success']:
            file_record.processing_status = "failed"
            file_record.file_metadata = {"error": result['error']}
            db.commit()
            return
        
        # Store datasets for each sheet
        for sheet_name, sheet_data in result['sheets'].items():
            df = sheet_data['dataframe']
            metadata = sheet_data['metadata']
            
            # Create dataset record
            dataset = Dataset(
                file_id=file_id,
                sheet_name=sheet_name,
                columns=metadata['columns'],
                row_count=metadata['row_count'],
                data_quality_score=metadata['data_quality_score']
            )
            
            db.add(dataset)
            db.flush()  # Get the dataset ID
            
            # Store the actual data
            data_storage = DataStorage(
                dataset_id=str(dataset.id),
                data=metadata  # Store metadata, actual DataFrame in memory
            )
            
            db.add(data_storage)
            
            # Cache DataFrame in AI service
            ai_service.store_dataframe(str(dataset.id), df)
        
        # Update file status to completed
        file_record.processing_status = "completed"
        file_record.file_metadata = result['file_info']
        db.commit()
        
    except Exception as e:
        # Update status to failed
        if file_record:
            file_record.processing_status = "failed"
            file_record.file_metadata = {"error": str(e)}
            db.commit()

@router.get("/{file_id}/status")
async def get_file_status(file_id: str, db: Session = Depends(get_db)):
    """Get file processing status"""
    
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Get associated datasets
    datasets = db.query(Dataset).filter(Dataset.file_id == file_id).all()
    
    return {
        "file_id": str(file_record.id),
        "filename": file_record.original_name,
        "status": file_record.processing_status,
        "upload_date": file_record.upload_date,
        "metadata": file_record.file_metadata,
        "datasets": [
            {
                "id": str(dataset.id),
                "sheet_name": dataset.sheet_name,
                "columns": dataset.columns,
                "row_count": dataset.row_count,
                "data_quality_score": dataset.data_quality_score
            }
            for dataset in datasets
        ]
    }

@router.get("/{file_id}/preview")
async def preview_file_data(file_id: str, sheet_name: str = None, db: Session = Depends(get_db)):
    """Get preview of file data"""
    
    file_record = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    
    if file_record.processing_status != "completed":
        raise HTTPException(status_code=400, detail="File is still processing")
    
    # Get dataset
    query = db.query(Dataset).filter(Dataset.file_id == file_id)
    if sheet_name:
        query = query.filter(Dataset.sheet_name == sheet_name)
    
    dataset = query.first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    # Get data storage
    data_storage = db.query(DataStorage).filter(DataStorage.dataset_id == str(dataset.id)).first()
    if not data_storage:
        raise HTTPException(status_code=404, detail="Dataset data not found")
    
    metadata = data_storage.data
    
    return DataPreviewResponse(
        columns=metadata['columns'],
        sample_data=metadata['sample_data'],
        data_types=metadata['data_types'],
        row_count=metadata['row_count'],
        summary_stats=metadata.get('column_stats', {})
    )
