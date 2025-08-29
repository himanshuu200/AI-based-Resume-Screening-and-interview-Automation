import React, { useState } from 'react';
import axios from 'axios';

const FileUpload = ({ onFileUpload }) => {
  const [dragOver, setDragOver] = useState(false);
  const [result, setResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleDrop = async (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) {
      await uploadFile(file);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (file) {
      await uploadFile(file);
    } else {
      console.error("No file selected");
    }
  };

  const uploadFile = async (file) => {
    if (!file) return;

    setIsLoading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post('http://localhost:5000/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(response.data);
      onFileUpload(file);
    } catch (error) {
      console.error('Upload error:', error.response?.data || error.message);
      setResult({ status: 'error', message: 'Failed to process file' });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="upload-section">
      <h2>Upload Resumes</h2>
      <div
        className={`drag-drop-area ${dragOver ? 'drag-over' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={() => setDragOver(false)}
      >
        <div className="plus-icon">+</div>
        <p>Drag and drop a file here</p>
        <label htmlFor="file-upload" className="file-input-label">
          {isLoading ? 'Processing...' : 'Select File'}
        </label>
        <input
          type="file"
          id="file-upload"
          name="file"  // Ensure this matches the backend's expected field name
          style={{ display: 'none' }}
          onChange={handleFileChange}
          disabled={isLoading}
        />
      </div>
      {result && (
        <div className={`result ${result.status}`}>
          <h3>
            {result.status === 'success' ? 'Success!' : 'Error'}
            <span className={`status ${result.status}`}>
              {result.status}
            </span>
          </h3>
          {result.status === 'success' ? (
            <div>
              <h4>Extracted Text:</h4>
              <p>{result.extracted_text}</p>
              <h4>Processed Data:</h4>
              <pre>{JSON.stringify(result.processed_data, null, 2)}</pre>
            </div>
          ) : (
            <p>{result.message}</p>
          )}
        </div>
      )}
    </div>
  );
};

export default FileUpload;
