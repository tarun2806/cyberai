import axios from 'axios';

// YOUR LOCAL IP ADDRESS
const API_URL = 'http://10.214.87.22:8000';

const api = axios.create({
    baseURL: API_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 10000,
});

export default api;
export { API_URL };
