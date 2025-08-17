import express from "express";
import fetch from "node-fetch";

const app = express();
app.use(express.json());

app.post("/query", async (req, res) => {
  const { question } = req.body;
  try {
    const resp = await fetch("http://127.0.0.1:5001/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question })
    });
    const data = await resp.json();
    res.json(data);
  } catch (err) {
    res.status(500).json({ error: err.toString() });
  }
});

app.listen(5002, () => console.log("Claude MCP bridge running on port 5002"));
