// src/models/FileMetadata.js
import { Schema, model } from "mongoose";

const FileMetadataSchema = new Schema({
  filename: { type: String, required: true },
  userId: { type: String, required: true },
  fileType: { type: String, required: true },
  size: { type: Number, required: true },
  uploadDate: { type: Date, default: Date.now },
  tags: [String],
});


FileMetadataSchema.index({ userId: 1 });
FileMetadataSchema.index({ uploadDate: -1 });

export default model("FileMetadata", FileMetadataSchema);
