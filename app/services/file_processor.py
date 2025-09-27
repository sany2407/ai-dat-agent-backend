import pandas as pd
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
import os
import hashlib
import uuid
from pathlib import Path
from fastapi import UploadFile

class FileProcessor:
    def __init__(self, upload_dir: str = "./uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(exist_ok=True)
    
    async def save_uploaded_file(self, file: UploadFile) -> str:
        """Save uploaded file to disk"""
        file_path = self.upload_dir / f"{uuid.uuid4()}_{file.filename}"
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        return str(file_path)
    
    def process_excel_file(self, file_path: str) -> Dict[str, Any]:
        """Process Excel or CSV file and extract metadata"""
        try:
            file_extension = Path(file_path).suffix.lower()
            sheets_data = {}
            
            if file_extension == '.csv':
                # Handle CSV files
                df = pd.read_csv(file_path)
                sheet_name = "Sheet1"  # Default sheet name for CSV
                
                # Clean and process the dataframe
                df_cleaned = self._clean_dataframe(df)
                
                # Generate metadata
                metadata = self._generate_metadata(df_cleaned, sheet_name)
                metadata['original_columns'] = list(df.columns)
                
                sheets_data[sheet_name] = {
                    'dataframe': df_cleaned,
                    'metadata': metadata
                }
                
                return {
                    'success': True,
                    'sheets': sheets_data,
                    'file_info': {
                        'total_sheets': 1,
                        'sheet_names': [sheet_name],
                        'file_type': 'csv'
                    }
                }
            
            elif file_extension in ['.xlsx', '.xls']:
                # Handle Excel files
                excel_file = pd.ExcelFile(file_path)
                
                for sheet_name in excel_file.sheet_names:
                    # Read each sheet
                    df = pd.read_excel(file_path, sheet_name=sheet_name)
                    
                    # Clean and process the dataframe
                    df_cleaned = self._clean_dataframe(df)
                    
                    # Generate metadata
                    metadata = self._generate_metadata(df_cleaned, sheet_name)
                    metadata['original_columns'] = list(df.columns)
                    
                    sheets_data[sheet_name] = {
                        'dataframe': df_cleaned,
                        'metadata': metadata
                    }
                
                return {
                    'success': True,
                    'sheets': sheets_data,
                    'file_info': {
                        'total_sheets': len(excel_file.sheet_names),
                        'sheet_names': excel_file.sheet_names,
                        'file_type': 'excel'
                    }
                }
            
            else:
                return {
                    'success': False,
                    'error': f'Unsupported file format: {file_extension}. Supported formats: .csv, .xlsx, .xls'
                }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize the dataframe"""
        df_cleaned = df.copy()
        
        # Handle unnamed columns
        unnamed_cols = [col for col in df_cleaned.columns if 'Unnamed:' in str(col)]
        for i, col in enumerate(unnamed_cols):
            df_cleaned.rename(columns={col: f'Column_{i+1}'}, inplace=True)
        
        # Clean column names (remove special characters, spaces)
        df_cleaned.columns = [self._clean_column_name(col) for col in df_cleaned.columns]
        
        # Remove completely empty rows
        df_cleaned.dropna(how='all', inplace=True)
        
        # Infer and convert data types
        df_cleaned = self._infer_data_types(df_cleaned)
        
        return df_cleaned
    
    def _clean_column_name(self, col_name: str) -> str:
        """Clean column names to be more standardized"""
        # Convert to string and strip whitespace
        name = str(col_name).strip()
        
        # Replace spaces and special characters with underscores
        import re
        name = re.sub(r'[^\w\s]', '_', name)
        name = re.sub(r'\s+', '_', name)
        
        # Remove consecutive underscores
        name = re.sub(r'_+', '_', name)
        
        # Remove leading/trailing underscores
        name = name.strip('_')
        
        # Ensure it doesn't start with a number
        if name and name[0].isdigit():
            name = f'col_{name}'
        
        return name if name else 'unnamed_column'
    
    def _infer_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Infer and convert appropriate data types"""
        df_converted = df.copy()
        
        for col in df_converted.columns:
            # Try to convert to numeric
            if df_converted[col].dtype == 'object':
                # Try datetime first
                try:
                    pd.to_datetime(df_converted[col])
                    df_converted[col] = pd.to_datetime(df_converted[col], errors='coerce')
                    continue
                except:
                    pass
                
                # Try numeric
                try:
                    df_converted[col] = pd.to_numeric(df_converted[col], errors='coerce')
                except:
                    pass
        
        return df_converted
    
    def _generate_metadata(self, df: pd.DataFrame, sheet_name: str) -> Dict[str, Any]:
        """Generate comprehensive metadata for the dataframe"""
        metadata = {
            'sheet_name': sheet_name,
            'columns': list(df.columns),
            'row_count': len(df),
            'column_count': len(df.columns),
            'data_types': df.dtypes.astype(str).to_dict(),
            'null_counts': df.isnull().sum().to_dict(),
            'data_quality_score': self._calculate_quality_score(df)
        }
        
        # Add column statistics
        column_stats = {}
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                column_stats[col] = {
                    'min': float(df[col].min()) if not pd.isna(df[col].min()) else None,
                    'max': float(df[col].max()) if not pd.isna(df[col].max()) else None,
                    'mean': float(df[col].mean()) if not pd.isna(df[col].mean()) else None,
                    'std': float(df[col].std()) if not pd.isna(df[col].std()) else None,
                    'unique_count': int(df[col].nunique())
                }
            else:
                column_stats[col] = {
                    'unique_count': int(df[col].nunique()),
                    'most_common': str(df[col].mode().iloc[0]) if not df[col].mode().empty else None
                }
        
        metadata['column_stats'] = column_stats
        
        # Generate sample data (first 5 rows)
        metadata['sample_data'] = df.head(5).fillna('').to_dict('records')
        
        return metadata
    
    def _calculate_quality_score(self, df: pd.DataFrame) -> float:
        """Calculate a data quality score (0-1)"""
        total_cells = df.shape[0] * df.shape[1]
        if total_cells == 0:
            return 0.0
        
        # Count non-null cells
        non_null_cells = df.count().sum()
        
        # Basic quality score based on completeness
        completeness_score = non_null_cells / total_cells
        
        # Additional quality factors could be added here
        # (data consistency, format consistency, etc.)
        
        return round(completeness_score, 2)
    
    def get_sample_data_string(self, df: pd.DataFrame, n_rows: int = 5) -> str:
        """Get a sample of data as a string for LLM context"""
        sample_df = df.head(n_rows)
        return sample_df.to_string(index=False)
