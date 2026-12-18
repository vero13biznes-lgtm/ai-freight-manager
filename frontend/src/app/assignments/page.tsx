"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { formatDate, cn, formatDateTime } from "@/lib/utils"
import {
  Plus,
  ChevronLeft,
  ChevronRight,
  Today,
  Calendar,
  CalendarDays,
  Truck,
  User,
  Package,
  MapPin,
  MoreHorizontal,
  Edit,
  Trash2,
  Loader2,
  AlertCircle,
} from "lucide-react"

export default function AssignmentsPage() {
  const router = useRouter()
  const { isAuthenticated } = useAuthStore()

  const [assignments, setAssignments] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [currentDate, setCurrentDate] = useState(new Date())
  const [view, setView] = useState<"month" | "week" | "day">("month")
  const [showModal, setShowModal] = useState(false)
  const [editingAssignment, setEditingAssignment] = useState<any>(null)
  const [vehicles, setVehicles] = useState<any[]>([])
  const [drivers, setDrivers] = useState<any[]>([])
  const [orders, setOrders] = useState<any[]>([])
  const [submitting, setSubmitting] = useState(false)
  const [formData, setFormData] = useState({
    vehicle_id: "",
    driver_id: "",
    order_id: "",
    start_date: "",
    end_date: "",
    status: "PLANNED",
    notes: "",
  })

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login")
      return
    }
    loadData()
    loadRefData()
  }, [isAuthenticated, router, currentDate, view])

  const loadData = async () => {
    try {
      setLoading(true)
      const start = getViewStartDate()
      const end = getViewEndDate()
      const data = await api.getAssignmentsCalendar(
        start.toISOString().split("T")[0],
        end.toISOString().split("T")[0]
      )
      setAssignments(data.events || [])
    } catch (error) {
      console.error("Failed to load assignments:", error)
    } finally {
      setLoading(false)
    }
  }

  const loadRefData = async () => {
    try {
      const [vehiclesData, driversData, ordersData] = await Promise.all([
        api.getVehicles({ page_size: 100, is_active: true }),
        api.getDrivers({ page_size: 100, is_available: true }),
        api.getOrders({ page_size: 100, status: "ASSIGNED,LOADING,IN_TRANSIT" }),
      ])
      setVehicles(vehiclesData.items || [])
      setDrivers(driversData.items || [])
      setOrders(ordersData.items || [])
    } catch (error) {
      console.error("Failed to load ref data:", error)
    }
  }

  const getViewStartDate = () => {
    const d = new Date(currentDate)
    if (view === "month") {
      d.setDate(1)
      d.setDate(d.getDate() - d.getDay()) // Start from Sunday
    } else if (view === "week") {
      d.setDate(d.getDate() - d.getDay())
    } else {
      d.setHours(0, 0, 0, 0)
    }
    return d
  }

  const getViewEndDate = () => {
    const d = new Date(getViewStartDate())
    if (view === "month") {
      d.setMonth(d.getMonth() + 1)
      d.setDate(d.getDate() + 6) // 6 weeks max
    } else if (view === "week") {
      d.setDate(d.getDate() + 6)
    } else {
      d.setDate(d.getDate() + 1)
    }
    return d
  }

  const navigateDate = (direction: "prev" | "next") => {
    const d = new Date(currentDate)
    if (view === "month") {
      d.setMonth(d.getMonth() + (direction === "next" ? 1 : -1))
    } else if (view === "week") {
      d.setDate(d.getDate() + (direction === "next" ? 7 : -7))
    } else {
      d.setDate(d.getDate() + (direction === "next" ? 1 : -1))
    }
    setCurrentDate(d)
  }

  const getDaysInView = () => {
    const days: Date[] = []
    const start = getViewStartDate()
    const end = getViewEndDate()
    const d = new Date(start)
    while (d <= end) {
      days.push(new Date(d))
      d.setDate(d.getDate() + 1)
    }
    return days
  }

  const getAssignmentsForDay = (date: Date) => {
    const dayStr = date.toISOString().split("T")[0]
    return assignments.filter(a => {
      const start = a.start_date.split("T")[0]
      const end = a.end_date ? a.end_date.split("T")[0] : start
      return start <= dayStr && end >= dayStr
    })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload = {
        ...formData,
        start_date: new Date(formData.start_date).toISOString(),
        end_date: formData.end_date ? new Date(formData.end_date).toISOString() : null,
      }
      if (editingAssignment) {
        await api.updateAssignment(editingAssignment.id, payload)
      } else {
        await api.createAssignment(payload)
      }
      setShowModal(false)
      resetForm()
      loadData()
    } catch (error: any) {
      console.error("Failed to save assignment:", error)
      alert(error.response?.data?.detail || "Nie udało się zapisać przydziału")
    } finally {
      setSubmitting(false)
    }
  }

  const handleEdit = (assignment: any) => {
    setEditingAssignment(assignment)
    setFormData({
      vehicle_id: assignment.vehicle_id,
      driver_id: assignment.driver_id || "",
      order_id: assignment.order_id || "",
      start_date: assignment.start_date.split("T")[0],
      end_date: assignment.end_date ? assignment.end_date.split("T")[0] : "",
      status: assignment.status,
      notes: assignment.notes || "",
    })
    setShowModal(true)
  }

  const handleDelete = async (id: string) => {
    if (!confirm("Czy na pewno usunąć ten przydział?")) return
    try {
      await api.deleteAssignment(id)
      loadData()
    } catch (error) {
      console.error("Failed to delete assignment:", error)
      alert("Nie udało się usunąć przydziału")
    }
  }

  const resetForm = () => {
    setEditingAssignment(null)
    setFormData({
      vehicle_id: "",
      driver_id: "",
      order_id: "",
      start_date: new Date().toISOString().split("T")[0],
      end_date: "",
      status: "PLANNED",
      notes: "",
    })
  }

  const openModal = () => {
    resetForm()
    setShowModal(true)
  }

  const isToday = (date: Date) => {
    const today = new Date()
    return date.toDateString() === today.toDateString()
  }

  const isCurrentMonth = (date: Date) => view !== "month" || date.getMonth() === currentDate.getMonth()

  const getStatusColor = (status: string) => {
    switch (status) {
      case "ACTIVE": return "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
      case "PLANNED": return "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400"
      case "COMPLETED": return "bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300"
      case "CANCELLED": return "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
      default: return "bg-slate-100 text-slate-700"
    }
  }

  if (!isAuthenticated) return null

  const days = getDaysInView()

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-dark-bg">
      <aside className="fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-dark-card border-r border-slate-200 dark:border-dark-border lg:translate-x-0">
        <div className="flex h-16 items-center justify-between px-6 border-b border-slate-200 dark:border-dark-border">
          <h1 className="text-xl font-bold text-primary-600">AI Freight Manager</h1>
        </div>
        <nav className="p-4 space-y-1">
          {[
            { href: "/dashboard", label: "Przegląd", icon: TrendingUp },
            { href: "/orders", label: "Zlecenia", icon: Package },
            { href: "/clients", label: "Klienci", icon: Users },
            { href: "/carriers", label: "Przewoźnicy", icon: Truck },
            { href: "/fleet", label: "Flota", icon: Truck },
            { href: "/map", label: "Mapa", icon: MapPin },
            { href: "/finance", label: "Finanse", icon: DollarSign },
            { href: "/settings", label: "Ustawienia", icon: Clock },
          ].map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                item.href === "/assignments" ? "bg-primary-50 text-primary-600 dark:bg-primary-900/20" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>

      <main className="lg:pl-64 min-h-screen">
        <header className="sticky top-0 z-40 h-16 bg-white dark:bg-dark-card border-b border-slate-200 dark:border-dark-border">
          <div className="flex h-full items-center justify-between px-6">
            <div className="flex items-center gap-4">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Przydziały pojazdów i kierowców</h2>
              <span className="badge badge-gray">{assignments.length} przydziałów</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="flex border border-slate-200 dark:border-dark-border rounded-lg overflow-hidden">
                {["month", "week", "day"].map(v => (
                  <button
                    key={v}
                    onClick={() => setView(v as any)}
                    className={cn("px-3 py-1.5 text-sm", view === v ? "bg-primary-100 text-primary-700" : "text-slate-600 hover:bg-slate-100")}
                  >
                    {v === "month" ? "Miesiąc" : v === "week" ? "Tydzień" : "Dzień"}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <button onClick={() => navigateDate("prev")} className="btn-secondary p-2"><ChevronLeft className="h-4 w-4" /></button>
                <span className="px-4 font-medium text-slate-900 dark:text-white min-w-[150px] text-center">
                  {view === "month" ? currentDate.toLocaleDateString("pl-PL", { month: "long", year: "numeric" }) :
                   view === "week" ? `Tydzień ${getWeekNumber(currentDate)}` :
                   currentDate.toLocaleDateString("pl-PL", { weekday: "long", day: "numeric", month: "long" })}
                </span>
                <button onClick={() => navigateDate("next")} className="btn-secondary p-2"><ChevronRight className="h-4 w-4" /></button>
                <button onClick={() => { setCurrentDate(new Date()); setView("month"); }} className="btn-secondary px-3 py-1.5 text-sm">Dzisiaj</button>
                <button onClick={openModal} className="btn-primary"><Plus className="h-4 w-4 mr-2" />Nowy przydział</button>
              </div>
            </div>
          </div>
        </header>

        <div className="p-6">
          {view === "month" ? (
            {/* Month View */}
            <div className="grid grid-cols-7 gap-1">
              {["Nd", "Pn", "Wt", "Śr", "Cz", "Pt", "So"].map((day, i) => (
                <div key={i} className="p-2 text-center text-sm font-medium text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/50 rounded-t-lg">{day}</div>
              ))}
              {days.map((day) => (
                <DayCell
                  key={day.toISOString()}
                  date={day}
                  assignments={getAssignmentsForDay(day)}
                  isToday={isToday(day)}
                  isCurrentMonth={isCurrentMonth(day)}
                  vehicles={vehicles}
                  drivers={drivers}
                  orders={orders}
                />
              ))}
            </div>
          ) : view === "week" ? (
            {/* Week View */}
            <div className="grid grid-cols-8 gap-1">
              <div className="p-2 bg-slate-50 dark:bg-slate-800/50" />
              {days.slice(0, 7).map((day) => (
                <WeekDayColumn key={day.toISOString()} date={day} assignments={getAssignmentsForDay(day)} isToday={isToday(day)} vehicles={vehicles} drivers={drivers} orders={orders} />
              ))}
            </div>
          ) : (
            {/* Day View */}
            <DayView date={currentDate} assignments={getAssignmentsForDay(currentDate)} vehicles={vehicles} drivers={drivers} orders={orders} />
          )}
        </div>
      </main>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-dark-card rounded-xl w-full max-w-xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-200 dark:border-dark-border flex justify-between items-center">
              <h3 className="text-lg font-semibold">{editingAssignment ? "Edytuj przydział" : "Nowy przydział"}</h3>
              <button onClick={() => { setShowModal(false); resetForm(); }} className="text-slate-500 hover:text-slate-700">×</button>
            </div>
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div>
                <label className="label">Pojazd *</label>
                <select value={formData.vehicle_id} onChange={e => setFormData({...formData, vehicle_id: e.target.value})} className="input" required>
                  <option value="">— Wybierz pojazd —</option>
                  {vehicles.map(v => <option key={v.id} value={v.id}>{v.reg_number} ({v.brand} {v.model})</option>)}
                </select>
              </div>
              <div>
                <label className="label">Kierowca</label>
                <select value={formData.driver_id} onChange={e => setFormData({...formData, driver_id: e.target.value})} className="input">
                  <option value="">— Brak kierowcy —</option>
                  {drivers.map(d => <option key={d.id} value={d.id}>{d.first_name} {d.last_name}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Zlecenie</label>
                <select value={formData.order_id} onChange={e => setFormData({...formData, order_id: e.target.value})} className="input">
                  <option value="">— Bez zlecenia —</option>
                  {orders.map(o => <option key={o.id} value={o.id}>{o.order_number} - {o.pickup_city} → {o.delivery_city}</option>)}
                </select>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Data rozpoczęcia *</label>
                  <input type="date" value={formData.start_date} onChange={e => setFormData({...formData, start_date: e.target.value})} className="input" required />
                </div>
                <div>
                  <label className="label">Data zakończenia</label>
                  <input type="date" value={formData.end_date} onChange={e => setFormData({...formData, end_date: e.target.value})} className="input" />
                </div>
              </div>
              <div>
                <label className="label">Status</label>
                <select value={formData.status} onChange={e => setFormData({...formData, status: e.target.value})} className="input">
                  <option value="PLANNED">Planowany</option>
                  <option value="ACTIVE">Aktywny</option>
                  <option value="COMPLETED">Zakończony</option>
                  <option value="CANCELLED">Anulowany</option>
                </select>
              </div>
              <div>
                <label className="label">Notatki</label>
                <textarea value={formData.notes} onChange={e => setFormData({...formData, notes: e.target.value})} className="input min-h-[80px]" rows={3} />
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t border-slate-200 dark:border-dark-border">
                <button type="button" onClick={() => { setShowModal(false); resetForm(); }} className="btn-secondary">Anuluj</button>
                <button type="submit" disabled={submitting} className="btn-primary">{submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : (editingAssignment ? "Zapisz zmiany" : "Utwórz przydział")}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function DayCell({ date, assignments, isToday, isCurrentMonth, vehicles, drivers, orders }: any) {
  const dayAssignments = assignments.filter((a: any) => {
    const start = a.start_date.split("T")[0]
    const end = a.end_date ? a.end_date.split("T")[0] : start
    const dayStr = date.toISOString().split("T")[0]
    return start <= dayStr && end >= dayStr
  })

  return (
    <div className={cn(
      "min-h-[100px] p-1 border border-slate-200 dark:border-dark-border relative",
      isToday && "bg-primary-50 dark:bg-primary-900/20",
      !isCurrentMonth && "bg-slate-50/50 dark:bg-slate-800/30"
    )}>
      <div className={cn("text-sm font-medium", isToday && "text-primary-600")}>{date.getDate()}</div>
      <div className="mt-1 space-y-1 max-h-[80px] overflow-y-auto">
        {dayAssignments.slice(0, 3).map((a: any) => (
          <AssignmentBadge key={a.id} assignment={a} vehicles={vehicles} drivers={drivers} orders={orders} />
        ))}
        {dayAssignments.length > 3 && (
          <div className="text-xs text-slate-500 text-center">+{dayAssignments.length - 3} więcej</div>
        )}
      </div>
    </div>
  )
}

function WeekDayColumn({ date, assignments, isToday, vehicles, drivers, orders }: any) {
  const dayAssignments = assignments.filter((a: any) => {
    const start = a.start_date.split("T")[0]
    const end = a.end_date ? a.end_date.split("T")[0] : start
    const dayStr = date.toISOString().split("T")[0]
    return start <= dayStr && end >= dayStr
  })

  return (
    <div className={cn("min-h-[400px] border border-slate-200 dark:border-dark-border", isToday && "bg-primary-50 dark:bg-primary-900/20")}>
      <div className={cn("p-2 text-center text-sm font-medium border-b border-slate-200 dark:border-dark-border", isToday && "bg-primary-100 dark:bg-primary-900/30 text-primary-700")}>
        {date.toLocaleDateString("pl-PL", { weekday: "short", day: "numeric" })}
      </div>
      <div className="p-2 space-y-1">
        {dayAssignments.map((a: any) => (
          <AssignmentBadge key={a.id} assignment={a} vehicles={vehicles} drivers={drivers} orders={orders} />
        ))}
      </div>
    </div>
  )
}

function DayView({ date, assignments, vehicles, drivers, orders }: any) {
  return (
    <div className="card p-6">
      <h3 className="text-lg font-semibold mb-4">{date.toLocaleDateString("pl-PL", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</h3>
      <div className="space-y-2">
        {assignments.length === 0 ? (
          <p className="text-center text-slate-500 py-8">Brak przydziałów w ten dzień</p>
        ) : (
          assignments.map((a: any) => <AssignmentBadge key={a.id} assignment={a} vehicles={vehicles} drivers={drivers} orders={orders} showTime />)
        )}
      </div>
    </div>
  )
}

function AssignmentBadge({ assignment, vehicles, drivers, orders, showTime }: any) {
  const vehicle = vehicles.find((v: any) => v.id === assignment.vehicle_id)
  const driver = assignment.driver_id ? drivers.find((d: any) => d.id === assignment.driver_id) : null
  const order = assignment.order_id ? orders.find((o: any) => o.id === assignment.order_id) : null

  return (
    <div className="bg-white dark:bg-dark-card border border-slate-200 dark:border-dark-border rounded p-2 text-xs shadow-sm hover:shadow-md transition-shadow">
      <div className="font-medium">{vehicle?.reg_number || "Brak pojazdu"}</div>
      {driver && <div className="text-slate-500">{driver.first_name} {driver.last_name}</div>}
      {order && <div className="text-primary-600">{order.order_number}</div>}
      {showTime && (
        <div className="text-slate-400 mt-1">
          {assignment.start_date.split("T")[1]?.slice(0,5)} - {assignment.end_date?.split("T")[1]?.slice(0,5) || "koniec dnia"}
        </div>
      )}
      <span className={cn("badge text-[10px] mt-1", getStatusColor(assignment.status))}>
        {assignment.status === "ACTIVE" ? "Aktywny" : assignment.status === "PLANNED" ? "Planowany" : assignment.status === "COMPLETED" ? "Zakończony" : "Anulowany"}
      </span>
    </div>
  )
}

function getStatusColor(status: string) {
  switch (status) {
    case "ACTIVE": return "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
    case "PLANNED": return "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400"
    case "COMPLETED": return "bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300"
    case "CANCELLED": return "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
    default: return "bg-slate-100 text-slate-700"
  }
}

function getWeekNumber(date: Date) {
  const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()))
  const dayNum = d.getUTCDay() || 7
  d.setUTCDate(d.getUTCDate() + 4 - dayNum)
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1))
  return Math.ceil((((d.getTime() - yearStart.getTime()) / 86400000) + 1) / 7)
}

import { TrendingUp, Package, Users, Truck as TruckIcon, MapPin, DollarSign, Clock, Calendar, CalendarDays } from "lucide-react"