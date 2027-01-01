import axios from "axios";
import { API_BASE } from "./api";

const API = axios.create({
  baseURL: API_BASE
});

export const sendMessage = async (payload) => {
  const res = await API.post("/chatbot/", payload);
  return res.data;
};
