import { createConnection } from "mongoose";
import { GridFSBucket } from "mongodb";
import { config } from "dotenv";

config();

const mongoURI = process.env.MONGODB_URI || "mongodb://localhost:27017/Trim";

// Create a connection to MongoDB
const conn = createConnection(mongoURI);

// Event handlers for connection
conn.on("error", (err) => {
  console.error("MongoDB connection error:", err);
  process.exit(1);
});

conn.once("open", () => {
  console.log("Connected to MongoDB");
});

// Create GridFSBucket instance
let gridFsBucket;
conn.once("open", () => {
  gridFsBucket = new GridFSBucket(conn.db, {
    bucketName: "fs",
  });
});

// Export the connection and GridFSBucket
export { conn, gridFsBucket };
