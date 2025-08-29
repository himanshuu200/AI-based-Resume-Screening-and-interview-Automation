// src/services/mlService.js
import { post } from "axios";

const ML_SERVICE_URL = "http://localhost:5000/predict";

const predict = async (fileId) => {
  try {
    const response = await post(ML_SERVICE_URL, { fileId });
    return response.data;
  } catch (error) {
    console.error("ML service error:", error);
    throw new Error("ML service unavailable");
  }
};

export default { predict };
