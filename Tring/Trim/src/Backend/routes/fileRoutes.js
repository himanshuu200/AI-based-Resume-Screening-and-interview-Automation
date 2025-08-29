// src/routes/fileRoutes.js
import { Router } from "express";
import multer, { memoryStorage } from "multer";
import { gridFsBucket } from "../DB/mongoConnection.js";
import FileMetadata, { find, findById } from "../models/FileMetadata.js";
import { body, validationResult } from "express-validator";

const router = Router();
const upload = multer({ storage: memoryStorage() });

// POST /upload
router.post(
  "/upload",
  upload.single("file"),
  [
    body("userId").isString().notEmpty(),
    body("fileType").isIn(["image", "csv", "pdf"]),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { userId, fileType } = req.body;
    const file = req.file;

    const uploadStream = gridFsBucket.openUploadStream(file.originalname, {
      metadata: { userId, fileType, uploadDate: new Date() },
    });

    uploadStream.write(file.buffer);
    uploadStream.end();

    const fileMetadata = new FileMetadata({
      filename: file.originalname,
      userId,
      fileType,
      size: file.size,
      uploadDate: new Date(),
    });

    await fileMetadata.save();

    res.status(201).json({
      message: "File uploaded successfully",
      fileId: fileMetadata._id,
    });
  }
);

// GET /files
router.get("/files", async (req, res) => {
  const files = await find();
  res.json(files);
});

// GET /files/:id
router.get("/files/:id", async (req, res) => {
  const fileId = req.params.id;
  const file = await findById(fileId);

  if (!file) {
    return res.status(404).json({ error: "File not found" });
  }

  const downloadStream = gridFsBucket.openDownloadStream(file._id);
  downloadStream.pipe(res);
});

// POST /predict
router.post("/predict", async (req, res) => {
  const { fileId } = req.body;

  // Call Python ML service via REST API
  const axios = require("axios");
  const ML_SERVICE_URL = "http://localhost:5000/predict";

  try {
    const response = await axios.post(ML_SERVICE_URL, { fileId });
    res.json(response.data);
  } catch (error) {
    console.error("ML service error:", error);
    res.status(500).json({ error: "ML service unavailable" });
  }
});

export default router;
