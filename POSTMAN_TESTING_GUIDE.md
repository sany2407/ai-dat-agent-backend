# 🧪 Postman Testing Guide for AI Data Agent Backend

## 🚀 Getting Started

### 1. Start the Server
Run one of these commands in your project directory:
```bash
# Option 1: PowerShell script
.\run_app.ps1

# Option 2: Batch file
.\run_app.bat

# Option 3: Manual activation
venv\Scripts\Activate.ps1
python main.py
```

The server will start on `http://localhost:8000`

---

## 📋 API Endpoints to Test

### 1. **Health Check** ✅
**Purpose:** Verify the server is running

- **Method:** `GET`
- **URL:** `http://localhost:8000/health`
- **Expected Response:**
```json
{
    "status": "healthy"
}
```

### 2. **Root Endpoint** 🏠
**Purpose:** Basic API info

- **Method:** `GET`
- **URL:** `http://localhost:8000/`
- **Expected Response:**
```json
{
    "message": "AI Data Agent API is running"
}
```

### 3. **API Documentation** 📚
**Purpose:** View interactive API docs

- **Method:** `GET`
- **URL:** `http://localhost:8000/docs`
- **Expected:** Swagger UI interface in browser

---

## 📁 File Upload Testing

### 4. **Upload Excel File** 📤
**Purpose:** Test file upload and processing

- **Method:** `POST`
- **URL:** `http://localhost:8000/api/v1/files/upload`
- **Headers:**
  - `Content-Type`: `multipart/form-data`
- **Body:** 
  - Select "form-data"
  - Key: `file`
  - Type: `File`
  - Value: Select an Excel file (.xlsx, .xls, or .csv)

**Expected Response:**
```json
{
    "file_id": "uuid-string",
    "filename": "your-file.xlsx",
    "status": "processing",
    "message": "File uploaded successfully. Processing in background."
}
```

**⚠️ Important:** Save the `file_id` from the response for subsequent tests!

### 5. **Check File Status** 📊
**Purpose:** Monitor file processing status

- **Method:** `GET`
- **URL:** `http://localhost:8000/api/v1/files/{file_id}/status`
- **Replace `{file_id}`** with the ID from upload response

**Expected Response:**
```json
{
    "file_id": "uuid-string",
    "filename": "your-file.xlsx",
    "status": "completed",
    "upload_date": "2024-01-01T12:00:00",
    "metadata": {
        "total_sheets": 1,
        "sheet_names": ["Sheet1"]
    },
    "datasets": [
        {
            "id": "dataset-uuid",
            "sheet_name": "Sheet1",
            "columns": ["Column1", "Column2"],
            "row_count": 100,
            "data_quality_score": 0.95
        }
    ]
}
```

### 6. **Preview File Data** 👁️
**Purpose:** View sample data from uploaded file

- **Method:** `GET`
- **URL:** `http://localhost:8000/api/v1/files/{file_id}/preview`
- **Query Parameters (optional):**
  - `sheet_name`: Specify which sheet to preview

**Expected Response:**
```json
{
    "columns": ["Column1", "Column2", "Column3"],
    "sample_data": [
        {"Column1": "value1", "Column2": "value2", "Column3": "value3"},
        {"Column1": "value4", "Column2": "value5", "Column3": "value6"}
    ],
    "data_types": {
        "Column1": "object",
        "Column2": "int64",
        "Column3": "float64"
    },
    "row_count": 100,
    "summary_stats": {
        "Column2": {
            "min": 1,
            "max": 100,
            "mean": 50.5
        }
    }
}
```

---

## 💬 AI Chat Testing

### 7. **Send Chat Message** 🤖
**Purpose:** Test natural language querying

- **Method:** `POST`
- **URL:** `http://localhost:8000/api/v1/chat/message`
- **Headers:**
  - `Content-Type`: `application/json`
- **Body (raw JSON):**
```json
{
    "dataset_id": "your-dataset-id-from-step-5",
    "message": "What are the top 5 values in Column1?"
}
```

**Expected Response:**
```json
{
    "response": "Here are the top 5 values in Column1: ...",
    "chart_config": {
        "type": "bar",
        "data": {...}
    },
    "conversation_id": "conversation-uuid",
    "execution_time": 2.34
}
```

### 8. **Get Chat History** 📜
**Purpose:** Retrieve conversation history

- **Method:** `GET`
- **URL:** `http://localhost:8000/api/v1/chat/history/{dataset_id}`

---

## 📈 Analytics Testing

### 9. **Get Dataset Summary** 📊
**Purpose:** Get comprehensive dataset analytics

- **Method:** `GET`
- **URL:** `http://localhost:8000/api/v1/analytics/summary/{dataset_id}`

**Expected Response:**
```json
{
    "dataset_info": {
        "id": "dataset-uuid",
        "sheet_name": "Sheet1",
        "row_count": 100,
        "column_count": 3,
        "data_quality_score": 0.95
    },
    "columns": ["Column1", "Column2", "Column3"],
    "data_types": {...},
    "column_statistics": {...},
    "quality_metrics": {...}
}
```

---

## 🔧 Testing Scenarios

### Scenario 1: Complete Workflow Test
1. ✅ Health check (`GET /health`)
2. 📤 Upload Excel file (`POST /files/upload`)
3. ⏳ Wait 5-10 seconds for processing
4. 📊 Check status until "completed" (`GET /files/{id}/status`)
5. 👁️ Preview data (`GET /files/{id}/preview`)
6. 💬 Ask a question (`POST /chat/message`)
7. 📈 Get analytics (`GET /analytics/summary/{dataset_id}`)

### Scenario 2: Error Handling Tests
- Upload invalid file (txt, pdf)
- Upload oversized file
- Query non-existent file ID
- Send empty chat message

---

## 📝 Sample Test Files

Create these sample Excel files for testing:

### Simple Test File (test_data.xlsx):
| Name | Age | City | Salary |
|------|-----|------|--------|
| John | 30 | NYC | 50000 |
| Jane | 25 | LA | 45000 |
| Bob | 35 | Chicago | 55000 |

### Sample Questions to Ask:
- "What is the average salary?"
- "Show me all people from NYC"
- "Who is the oldest person?"
- "What cities are in the data?"
- "Create a summary of the data"

---

## 🚨 Common Issues & Solutions

### ❌ Server Not Starting
- Check if virtual environment is activated
- Verify all dependencies are installed: `pip install -r requirements.txt`
- Check if port 8000 is already in use

### ❌ File Upload Fails
- Ensure file is .xlsx, .xls, or .csv format
- Check file size (max 100MB by default)
- Verify Content-Type is multipart/form-data

### ❌ Chat Not Working
- Ensure OpenAI API key is set in .env file
- Check if dataset processing is completed
- Verify dataset_id is correct

### ❌ Database Errors
- Check DATABASE_URL in .env file
- Ensure PostgreSQL connection is working

---

## 🎯 Success Indicators

✅ **Healthy API:** All GET endpoints return 200 status
✅ **File Processing:** Upload → Processing → Completed status flow
✅ **Data Preview:** Sample data displays correctly
✅ **AI Responses:** Chat returns meaningful answers
✅ **No Errors:** All requests return appropriate status codes

---

## 📚 Additional Resources

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **Health Check:** `http://localhost:8000/health`

Happy Testing! 🎉