# Test the complete workflow: upload -> status -> chat
Write-Host "🧪 Testing AI Data Agent Workflow..." -ForegroundColor Green

# Create multipart form data for file upload
$boundary = [System.Guid]::NewGuid().ToString()
$LF = "`r`n"
$filePath = "sample_test_data.csv"
$fileBytes = [System.IO.File]::ReadAllBytes($filePath)

$bodyLines = @()
$bodyLines += "--$boundary"
$bodyLines += 'Content-Disposition: form-data; name="file"; filename="sample_test_data.csv"'
$bodyLines += "Content-Type: text/csv"
$bodyLines += ""
$bodyLines += [System.Text.Encoding]::UTF8.GetString($fileBytes)
$bodyLines += "--$boundary--"
$body = $bodyLines -join $LF

try {
    # Step 1: Upload file
    Write-Host "📤 Uploading file..." -ForegroundColor Yellow
    $uploadResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/files/upload" -Method POST -Body $body -ContentType "multipart/form-data; boundary=$boundary"
    $fileId = $uploadResponse.file_id
    Write-Host "✅ File uploaded! ID: $fileId" -ForegroundColor Green
    
    # Step 2: Wait and check status
    Write-Host "⏳ Waiting for processing..." -ForegroundColor Yellow
    Start-Sleep 5
    
    $statusResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/files/$fileId/status" -Method GET
    Write-Host "📊 Status: $($statusResponse.status)" -ForegroundColor Cyan
    
    if ($statusResponse.datasets -and $statusResponse.datasets.Count -gt 0) {
        $datasetId = $statusResponse.datasets[0].id
        Write-Host "✅ Dataset ID: $datasetId" -ForegroundColor Green
        
        # Step 3: Test chat
        Write-Host "💬 Testing chat..." -ForegroundColor Yellow
        $chatBody = @{
            dataset_id = $datasetId
            message = "What columns are in this dataset?"
        } | ConvertTo-Json
        
        $chatResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/chat/message" -Method POST -Body $chatBody -ContentType "application/json"
        
        Write-Host "🤖 AI Response:" -ForegroundColor Magenta
        Write-Host $chatResponse.response -ForegroundColor White
        
        if ($chatResponse.response -ne "Dataset not found in cache. Please try re-uploading the file.") {
            Write-Host "🎉 SUCCESS! AI is working!" -ForegroundColor Green
        } else {
            Write-Host "❌ Still cache issue" -ForegroundColor Red
        }
    } else {
        Write-Host "❌ No datasets found" -ForegroundColor Red
    }
    
} catch {
    Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
}