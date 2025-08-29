import React, { useState } from "react";
import Navbar from "./Backend/Frontend/Navbar";
import FileUpload from "./Backend/Frontend/FileUpload";
import FileList from "./Backend/Frontend/FileList";
import "./Backend/Style.css"

const App = () => {
  const [files, setFiles] = useState([]);

  const handleFileUpload = (uploadedFiles) => {
    const newFiles = Array.from(uploadedFiles).map((file) => ({
      name: file.name,
      type: file.type,
      uploadDate: new Date(),
    }));
    setFiles([...files, ...newFiles]);
  };

  return (
    <div className="container">
      <Navbar />
      <FileUpload onFileUpload={handleFileUpload} />
      <FileList files={files} />
    </div>
  );
};

export default App;
