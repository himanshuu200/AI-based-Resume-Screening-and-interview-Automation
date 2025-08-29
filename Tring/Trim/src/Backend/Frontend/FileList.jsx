import React from 'react';

const FileList = ({ files }) => {
  if (files.length === 0) {
    return <p>No files uploaded yet.</p>;
  }

  return (
    <div className="file-list">
      <h2>Uploaded Files</h2>
      <table className="file-table">
        <thead>
          <tr>
            <th>File Name</th>
            <th>Type</th>
            <th>Upload Date</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {files.map((file, index) => (
            <tr key={index}>
              <td>{file.name}</td>
              <td>{file.type}</td>
              <td>{new Date(file.uploadDate).toLocaleString()}</td>
              <td>
                <span className="status success">Processed</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default FileList;
