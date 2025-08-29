// src/db/gridfsOperations.js
import { gridFsBucket } from "./mongoConnection.js";

const uploadFile = (filename, buffer, metadata) => {
  const uploadStream = gridFsBucket.openUploadStream(filename, { metadata });
  uploadStream.write(buffer);
  uploadStream.end();
  return uploadStream.id;
};

const downloadFile = (fileId, res) => {
  const downloadStream = gridFsBucket.openDownloadStream(fileId);
  downloadStream.pipe(res);
};

export default { uploadFile, downloadFile };
