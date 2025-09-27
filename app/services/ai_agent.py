import os
import sys
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
import json
import hashlib
from datetime import datetime, timedelta
import traceback
import io
import contextlib

# Import the LangGraph agent (assuming it's in the same project)
from app.agents.langgraph_orchestrator import ExcelDataAnalysisAgent

class AIAnalysisService:
    _instance = None
    
    def __new__(cls, openai_api_key: str = None):
        if cls._instance is None:
            cls._instance = super(AIAnalysisService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, openai_api_key: str = None):
        if not hasattr(self, '_initialized') or not self._initialized:
            if openai_api_key:
                self.agent = ExcelDataAnalysisAgent(openai_api_key)
                self.data_cache = {}  # In-memory cache for DataFrames
                self._initialized = True
                print(f"DEBUG: Created new AI service instance with key: {openai_api_key[:10]}...")
            else:
                print("DEBUG: AI service not initialized - missing API key")
        else:
            print(f"DEBUG: Using existing AI service instance with {len(self.data_cache)} cached datasets")
    
    def store_dataframe(self, dataset_id: str, df: pd.DataFrame):
        """Store DataFrame in memory cache"""
        print(f"DEBUG: Storing dataset {dataset_id} with shape {df.shape}")
        print(f"DEBUG: Columns: {list(df.columns)}")
        self.data_cache[dataset_id] = df
        print(f"DEBUG: Total cached datasets: {len(self.data_cache)}")
        print(f"DEBUG: Cache keys: {list(self.data_cache.keys())}")
    
    def analyze_question(
        self, 
        question: str, 
        dataset_id: str, 
        dataset_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user question using the LangGraph agent"""
        
        print(f"DEBUG: Analyzing question for dataset_id: {dataset_id}")
        print(f"DEBUG: Available datasets in cache: {list(self.data_cache.keys())}")
        print(f"DEBUG: Dataset info: {dataset_info}")
        
        if dataset_id not in self.data_cache:
            print(f"DEBUG: Dataset {dataset_id} not found in cache")
            return {
                "explanation": "Dataset not found in cache. Please try re-uploading the file.",
                "error": "Dataset not in cache",
                "understanding": "The dataset was not properly loaded into memory."
            }
        
        df = self.data_cache[dataset_id]
        print(f"DEBUG: Found dataset with shape: {df.shape}")
        print(f"DEBUG: Columns: {list(df.columns)}")
        
        # Generate sample data string
        sample_data = self._get_sample_data_string(df)
        print(f"DEBUG: Sample data: {sample_data[:200]}...")
        
        try:
            # Use the LangGraph agent
            print("DEBUG: Calling LangGraph agent...")
            result = self.agent.analyze_question(
                question=question,
                dataset_info=dataset_info,
                data_sample=sample_data
            )
            print(f"DEBUG: Agent result: {result}")
            
            # Execute the generated code if available
            if result.get("code") and not result.get("error"):
                print(f"DEBUG: Executing generated code: {result.get('code')}")
                execution_result = self._execute_code_safely(
                    code=result["code"],
                    df=df
                )
                result.update(execution_result)
                print(f"DEBUG: Execution result: {execution_result}")
            
            return result
        except Exception as e:
            print(f"DEBUG: Error in analyze_question: {str(e)}")
            print(f"DEBUG: Traceback: {traceback.format_exc()}")
            return {
                "explanation": f"An error occurred while analyzing your question: {str(e)}",
                "error": str(e),
                "understanding": "Failed to process the question due to an internal error."
            }
    
    def _get_sample_data_string(self, df: pd.DataFrame, n_rows: int = 5) -> str:
        """Convert DataFrame sample to string for LLM context"""
        sample_df = df.head(n_rows).fillna('')
        
        # Create a clean string representation
        buffer = io.StringIO()
        sample_df.to_csv(buffer, index=False)
        return buffer.getvalue()
    
    def _execute_code_safely(self, code: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Execute pandas code safely in a restricted environment"""
        try:
            # Create a safe execution environment
            safe_globals = {
                'pd': pd,
                'np': np,
                'df': df.copy(),  # Work with a copy to avoid modifying original
                '__builtins__': {
                    'len': len,
                    'str': str,
                    'int': int,
                    'float': float,
                    'bool': bool,
                    'list': list,
                    'dict': dict,
                    'tuple': tuple,
                    'set': set,
                    'min': min,
                    'max': max,
                    'sum': sum,
                    'round': round,
                    'sorted': sorted,
                    'range': range,
                    'enumerate': enumerate,
                    'zip': zip
                }
            }
            
            safe_locals = {}
            
            # Capture stdout to get print outputs
            old_stdout = sys.stdout
            sys.stdout = captured_output = io.StringIO()
            
            try:
                # Execute the code
                exec(code, safe_globals, safe_locals)
                
                # Get the analysis result
                analysis_result = safe_locals.get('analysis_result')
                
                # Get any printed output
                printed_output = captured_output.getvalue()
                
            finally:
                sys.stdout = old_stdout
            
            # Format the result
            if analysis_result is not None:
                # Convert pandas objects to JSON-serializable format
                if isinstance(analysis_result, pd.DataFrame):
                    result_data = {
                        "type": "dataframe",
                        "data": analysis_result.fillna('').to_dict('records'),
                        "columns": list(analysis_result.columns),
                        "shape": analysis_result.shape
                    }
                elif isinstance(analysis_result, pd.Series):
                    result_data = {
                        "type": "series",
                        "data": analysis_result.fillna('').to_dict(),
                        "name": analysis_result.name
                    }
                elif isinstance(analysis_result, (int, float, str, bool)):
                    result_data = {
                        "type": "scalar",
                        "value": analysis_result
                    }
                else:
                    result_data = {
                        "type": "other",
                        "value": str(analysis_result)
                    }
                
                return {
                    "execution_success": True,
                    "result": result_data,
                    "printed_output": printed_output.strip() if printed_output.strip() else None
                }
            else:
                return {
                    "execution_success": True,
                    "result": {"type": "none", "message": "Code executed but no result stored in 'analysis_result'"},
                    "printed_output": printed_output.strip() if printed_output.strip() else None
                }
        
        except Exception as e:
            return {
                "execution_success": False,
                "execution_error": str(e),
                "traceback": traceback.format_exc()
            }
    
    def generate_cache_key(self, question: str, dataset_id: str) -> str:
        """Generate cache key for query results"""
        combined = f"{question}_{dataset_id}"
        return hashlib.md5(combined.encode()).hexdigest()