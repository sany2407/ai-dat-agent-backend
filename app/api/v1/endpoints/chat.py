from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import time
import uuid
from datetime import datetime
import pandas as pd

from app.core.database import get_db
from app.core.config import settings
from app.models.database import Dataset, Conversation, DataStorage
from app.models.schemas import ChatRequest, ChatResponse, ChatMessage
from app.services.ai_agent import AIAnalysisService

router = APIRouter()
ai_service = AIAnalysisService(settings.openai_api_key)

def generate_simple_response(question: str, dataset_info: dict) -> dict:
    """Generate a simple response based on dataset info without complex AI"""
    question_lower = question.lower()
    
    # Basic question handling
    if "column" in question_lower:
        columns = dataset_info.get('columns', [])
        return {
            "explanation": f"This dataset has {len(columns)} columns: {', '.join(columns)}",
            "understanding": "User asked about the columns in the dataset",
            "chart_suggestion": "A table showing all column names would be appropriate"
        }
    
    elif "row" in question_lower or "record" in question_lower:
        row_count = dataset_info.get('row_count', 0)
        return {
            "explanation": f"This dataset contains {row_count} rows of data.",
            "understanding": "User asked about the number of rows/records",
            "chart_suggestion": "A summary table showing dataset dimensions"
        }
    
    elif "data type" in question_lower or "type" in question_lower:
        data_types = dataset_info.get('data_types', {})
        type_summary = ", ".join([f"{col}: {dtype}" for col, dtype in data_types.items()])
        return {
            "explanation": f"The data types in this dataset are: {type_summary}",
            "understanding": "User asked about data types of columns",
            "chart_suggestion": "A table showing columns and their data types"
        }
    
    elif "quality" in question_lower:
        quality_score = dataset_info.get('data_quality_score', 0)
        return {
            "explanation": f"The data quality score for this dataset is {quality_score} (on a scale of 0-1).",
            "understanding": "User asked about data quality",
            "chart_suggestion": "A quality metrics dashboard would be useful"
        }
    
    elif "sample" in question_lower or "preview" in question_lower:
        sample_data = dataset_info.get('sample_data', [])
        if sample_data:
            return {
                "explanation": f"Here's a sample of the data: {sample_data[:3]}",
                "understanding": "User asked for a sample/preview of the data",
                "chart_suggestion": "A table showing the first few rows"
            }
    
    elif "summary" in question_lower:
        columns = dataset_info.get('columns', [])
        row_count = dataset_info.get('row_count', 0)
        quality_score = dataset_info.get('data_quality_score', 0)
        return {
            "explanation": f"Dataset summary: {len(columns)} columns, {row_count} rows, quality score: {quality_score}",
            "understanding": "User asked for a summary of the dataset",
            "chart_suggestion": "A dashboard showing key dataset metrics"
        }
    
    else:
        # Fallback response
        columns = dataset_info.get('columns', [])
        row_count = dataset_info.get('row_count', 0)
        return {
            "explanation": f"I can help you analyze this dataset which has {len(columns)} columns ({', '.join(columns[:3])}{'...' if len(columns) > 3 else ''}) and {row_count} rows. Try asking about columns, data types, or a summary!",
            "understanding": "General question about the dataset",
            "chart_suggestion": "A general overview chart would be helpful"
        }

@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest, db: Session = Depends(get_db)):
    """Send a message and get AI response"""
    
    start_time = time.time()
    
    # The request.dataset_id is actually a file_id from the frontend
    # Find the dataset using the file_id
    dataset = db.query(Dataset).filter(Dataset.file_id == request.dataset_id).first()
    if not dataset:
        # Also check if it's already a dataset_id for backwards compatibility
        dataset = db.query(Dataset).filter(Dataset.id == request.dataset_id).first()
        if not dataset:
            print(f"DEBUG CHAT: No dataset found for file_id or dataset_id: {request.dataset_id}")
            # List all datasets for debugging
            all_datasets = db.query(Dataset).all()
            print(f"DEBUG CHAT: Available datasets: {[(str(d.id), str(d.file_id)) for d in all_datasets]}")
            raise HTTPException(status_code=404, detail="Dataset not found")
    
    # Get dataset metadata using the actual dataset.id
    data_storage = db.query(DataStorage).filter(DataStorage.dataset_id == str(dataset.id)).first()
    if not data_storage:
        print(f"DEBUG CHAT: No data storage found for dataset.id: {dataset.id}")
        # List all data storage entries for debugging
        all_storage = db.query(DataStorage).all()
        print(f"DEBUG CHAT: Available data storage: {[s.dataset_id for s in all_storage]}")
        raise HTTPException(status_code=404, detail="Dataset data not found")
    
    try:
        print(f"DEBUG CHAT: Processing message '{request.message}' for dataset {request.dataset_id}")
        print(f"DEBUG CHAT: Dataset info keys: {list(data_storage.data.keys()) if data_storage.data else 'None'}")
        
        # Create a simple AI response using the available data
        # Bypass complex AI agent for now and provide direct answers
        result = generate_simple_response(
            question=request.message,
            dataset_info=data_storage.data
        )
        print(f"DEBUG CHAT: Generated result: {result}")
        
        # Create or update conversation
        conversation_id = request.conversation_id or str(uuid.uuid4())
        
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            conversation = Conversation(
                id=conversation_id,
                dataset_id=request.dataset_id,
                messages=[]
            )
            db.add(conversation)
        
        # Add messages to conversation
        current_time = datetime.utcnow()
        user_message = ChatMessage(
            role="user",
            content=request.message,
            timestamp=current_time
        )
        
        assistant_message = ChatMessage(
            role="assistant",
            content=result.get("explanation", "I couldn't analyze your question."),
            timestamp=current_time,
            metadata={
                "chart_suggestion": result.get("chart_suggestion"),
                "execution_details": result.get("execution_success"),
                "code_generated": result.get("code") is not None
            }
        )
        
        # Update conversation messages
        if not conversation.messages:
            conversation.messages = []
        
        # Convert messages to dict with proper datetime serialization
        user_msg_dict = user_message.dict()
        user_msg_dict['timestamp'] = user_msg_dict['timestamp'].isoformat() if user_msg_dict.get('timestamp') else None
        
        assistant_msg_dict = assistant_message.dict()
        assistant_msg_dict['timestamp'] = assistant_msg_dict['timestamp'].isoformat() if assistant_msg_dict.get('timestamp') else None
        
        conversation.messages.extend([
            user_msg_dict,
            assistant_msg_dict
        ])
        
        db.commit()
        
        execution_time = time.time() - start_time
        
        # Handle chart_config - convert string suggestion to dict or None
        chart_suggestion = result.get("chart_suggestion")
        chart_config = None
        if chart_suggestion and isinstance(chart_suggestion, str):
            chart_config = {
                "type": "suggestion",
                "description": chart_suggestion
            }
        elif isinstance(chart_suggestion, dict):
            chart_config = chart_suggestion
        
        return ChatResponse(
            response=result.get("explanation", "I couldn't analyze your question."),
            chart_config=chart_config,
            conversation_id=conversation_id,
            execution_time=execution_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")

@router.get("/history/{dataset_id}")
async def get_chat_history(dataset_id: str, db: Session = Depends(get_db)):
    """Get chat history for a dataset"""
    
    conversations = db.query(Conversation).filter(
        Conversation.dataset_id == dataset_id
    ).order_by(Conversation.updated_at.desc()).all()
    
    return {
        "conversations": [
            {
                "id": str(conv.id),
                "messages": conv.messages,
                "created_at": conv.created_at,
                "updated_at": conv.updated_at
            }
            for conv in conversations
        ]
    }

@router.delete("/history/{conversation_id}")
async def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    """Delete a conversation"""
    
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    db.delete(conversation)
    db.commit()
    
    return {"message": "Conversation deleted successfully"}