import axios from "axios";

const API_BASE = "http://127.0.0.1:8000/api";

// 🟢 Solve ADOMC problem
export const solveADOMC = async (weights, iterations = 100, algorithm = "sa") => {
  const res = await axios.post(`${API_BASE}/solve`, {
    weights,
    iterations,
    algorithm,
  });
  return res.data;
};