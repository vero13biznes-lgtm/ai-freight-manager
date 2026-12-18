import axios, { AxiosInstance, InternalAxiosRequestConfig } from "axios"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

class ApiClient {
  private client: AxiosInstance
  private accessToken: string | null = null

  constructor() {
    this.client = axios.create({
      baseURL: `${API_URL}/api/v1`,
      headers: {
        "Content-Type": "application/json",
      },
      timeout: 30000,
    })

    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        if (this.accessToken) {
          config.headers.Authorization = `Bearer ${this.accessToken}`
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        if (error.response?.status === 401) {
          this.clearToken()
          if (typeof window !== "undefined") {
            window.location.href = "/auth/login"
          }
        }
        return Promise.reject(error)
      }
    )
  }

  setToken(token: string | null) {
    this.accessToken = token
    if (typeof window !== "undefined") {
      if (token) {
        localStorage.setItem("access_token", token)
      } else {
        localStorage.removeItem("access_token")
      }
    }
  }

  getToken(): string | null {
    if (this.accessToken) return this.accessToken
    if (typeof window !== "undefined") {
      return localStorage.getItem("access_token")
    }
    return null
  }

  clearToken() {
    this.accessToken = null
    if (typeof window !== "undefined") {
      localStorage.removeItem("access_token")
    }
  }

  async init() {
    const token = this.getToken()
    if (token) {
      this.setToken(token)
    }
  }

  // Auth
  async login(email: string, password: string) {
    const response = await this.client.post("/auth/login", { email, password })
    this.setToken(response.data.access_token)
    return response.data
  }

  async register(data: {
    email: string
    password: string
    name: string
    company_name: string
    company_slug: string
  }) {
    const response = await this.client.post("/auth/register", data)
    this.setToken(response.data.access_token)
    return response.data
  }

  async getMe() {
    const response = await this.client.get("/auth/me")
    return response.data
  }

  async logout() {
    this.clearToken()
  }

  // Generic CRUD
  async list<T>(endpoint: string, params?: Record<string, any>) {
    const response = await this.client.get(endpoint, { params })
    return response.data
  }

  async get<T>(endpoint: string, id: string) {
    const response = await this.client.get(`${endpoint}/${id}`)
    return response.data
  }

  async create<T>(endpoint: string, data: any) {
    const response = await this.client.post(endpoint, data)
    return response.data
  }

  async update<T>(endpoint: string, id: string, data: any) {
    const response = await this.client.patch(`${endpoint}/${id}`, data)
    return response.data
  }

  async delete(endpoint: string, id: string) {
    await this.client.delete(`${endpoint}/${id}`)
  }

  // Orders specific
  async calculateMargin(orderId: string) {
    const response = await this.client.post(`/orders/${orderId}/calculate-margin`)
    return response.data
  }

  async findCarriers(orderId: string) {
    const response = await this.client.post(`/orders/${orderId}/find-carriers`)
    return response.data
  }

  async planRoute(orderId: string) {
    const response = await this.client.post(`/orders/${orderId}/plan-route`)
    return response.data
  }

  // AI specific
  async analyzeEmail(data: { email_content: string; subject?: string; sender?: string }) {
    const response = await this.client.post("/ai/analyze-incoming-email", data)
    return response.data
  }

  async matchCarrier(orderId: string) {
    const response = await this.client.post("/ai/match-carrier", { order_id: orderId })
    return response.data
  }

  async getOwnerDashboard() {
    const response = await this.client.get("/ai/owner-dashboard")
    return response.data
  }

  // Dashboard
  async getKpis(days = 30) {
    const response = await this.client.get("/dashboard/kpis", { params: { days } })
    return response.data
  }

  async getTopClients(limit = 10, days = 30) {
    const response = await this.client.get("/dashboard/top-clients", { params: { limit, days } })
    return response.data
  }

  async getTopRoutes(limit = 10, days = 30) {
    const response = await this.client.get("/dashboard/top-routes", { params: { limit, days } })
    return response.data
  }

  async getAlerts() {
    const response = await this.client.get("/dashboard/alerts")
    return response.data
  }

  // Routes
  async calculateRoute(data: {
    pickup_lat: number
    pickup_lng: number
    delivery_lat: number
    delivery_lng: number
    waypoints?: any[]
    vehicle_type?: string
  }) {
    const response = await this.client.post("/routes/calculate", data)
    return response.data
  }

  // Available vehicles/drivers
  async getAvailableVehicles(dateFrom: string, dateTo: string, type?: string) {
    const response = await this.client.get("/vehicles/available", {
      params: { date_from: dateFrom, date_to: dateTo, type },
    })
    return response.data
  }

  async getAvailableDrivers(dateFrom: string, dateTo: string) {
    const response = await this.client.get("/drivers/available", {
      params: { date_from: dateFrom, date_to: dateTo },
    })
    return response.data
  }

  // Contacts
  async getContacts(params?: Record<string, any>) {
    const response = await this.client.get("/contacts", { params })
    return response.data
  }

  async getContact(id: string) {
    const response = await this.client.get(`/contacts/${id}`)
    return response.data
  }

  async createContact(data: any) {
    const response = await this.client.post("/contacts", data)
    return response.data
  }

  async updateContact(id: string, data: any) {
    const response = await this.client.patch(`/contacts/${id}`, data)
    return response.data
  }

  async deleteContact(id: string) {
    await this.client.delete(`/contacts/${id}`)
  }

  // Activities
  async getActivities(params?: Record<string, any>) {
    const response = await this.client.get("/activities", { params })
    return response.data
  }

  async createActivity(data: any) {
    const response = await this.client.post("/activities", data)
    return response.data
  }

  async updateActivity(id: string, data: any) {
    const response = await this.client.patch(`/activities/${id}`, data)
    return response.data
  }

  // Deals
  async getDeals(params?: Record<string, any>) {
    const response = await this.client.get("/deals", { params })
    return response.data
  }

  async getDealsKanban() {
    const response = await this.client.get("/deals/kanban")
    return response.data
  }

  async getDeal(id: string) {
    const response = await this.client.get(`/deals/${id}`)
    return response.data
  }

  async createDeal(data: any) {
    const response = await this.client.post("/deals", data)
    return response.data
  }

  async updateDeal(id: string, data: any) {
    const response = await this.client.patch(`/deals/${id}`, data)
    return response.data
  }

  async convertDealToOrder(dealId: string) {
    const response = await this.client.post(`/deals/${dealId}/convert-to-order`)
    return response.data
  }

  // Tasks
  async getTasks(params?: Record<string, any>) {
    const response = await this.client.get("/tasks", { params })
    return response.data
  }

  async getMyTasks(params?: Record<string, any>) {
    const response = await this.client.get("/tasks/my", { params })
    return response.data
  }

  async getTask(id: string) {
    const response = await this.client.get(`/tasks/${id}`)
    return response.data
  }

  async createTask(data: any) {
    const response = await this.client.post("/tasks", data)
    return response.data
  }

  async updateTask(id: string, data: any) {
    const response = await this.client.patch(`/tasks/${id}`, data)
    return response.data
  }

  async completeTask(id: string) {
    const response = await this.client.post(`/tasks/${id}/complete`)
    return response.data
  }

  // Assignments
  async getAssignments(params?: Record<string, any>) {
    const response = await this.client.get("/assignments", { params })
    return response.data
  }

  async getAssignmentsCalendar(dateFrom: string, dateTo: string) {
    const response = await this.client.get("/assignments/calendar", {
      params: { date_from: dateFrom, date_to: dateTo },
    })
    return response.data
  }

  async createAssignment(data: any) {
    const response = await this.client.post("/assignments", data)
    return response.data
  }

  async updateAssignment(id: string, data: any) {
    const response = await this.client.patch(`/assignments/${id}`, data)
    return response.data
  }

  async deleteAssignment(id: string) {
    await this.client.delete(`/assignments/${id}`)
  }
}

export const api = new ApiClient()

// Initialize on client side
if (typeof window !== "undefined") {
  api.init()
}