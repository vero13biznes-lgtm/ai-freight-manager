"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { formatDate, cn, getStatusColor, getStatusLabel } from "@/lib/utils"
import {
  Plus,
  Search,
  Filter,
  Calendar,
  User,
  Building,
  Truck,
  Flag,
  CheckCircle,
  MoreHorizontal,
  Edit,
  Trash2,
  Loader2,
  ChevronDown,
} from "lucide-react"

const STATUS_OPTIONS = [
  { value: "", label: "Wszystkie" },
  { value: "PENDING", label: "Oczekujące" },
  { value: "IN_PROGRESS", label: "W trakcie" },
  { value: "COMPLETED", label: "Ukończone" },
  { value: "OVERDUE", label: "Przeterminowane" },
]

const PRIORITY_OPTIONS = [
  { value: "", label: "Wszystkie" },
  { value: "LOW", label: "Niski" },
  { value: "MEDIUM", label: "Średni" },
  { value: "HIGH", label: "Wysoki" },
  { value: "URGENT", label: "Krytyczny" },
]

const TYPE_OPTIONS = [
  { value: "", label: "Wszystkie" },
  { value: "CALL", label: "Telefon" },
  { value: "EMAIL", label: "Email" },
  { value: "MEETING", label: "Spotkanie" },
  { value: "FOLLOW_UP", label: "Follow-up" },
  { value: "DOCUMENT", label: "Dokument" },
  { value: "QUOTE", label: "Oferta" },
]

export default function TasksPage() {
  const router = useRouter()
  const { isAuthenticated, user } = useAuthStore()

  const [tasks, setTasks] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [view, setView] = useState<"my" | "all">("my")
  const [filters, setFilters] = useState({
    status: "",
    priority: "",
    type: "",
    search: "",
  })
  const [showModal, setShowModal] = useState(false)
  const [editingTask, setEditingTask] = useState<any>(null)
  const [clients, setClients] = useState<any[]>([])
  const [carriers, setCarriers] = useState<any[]>([])
  const [contacts, setContacts] = useState<any[]>([])
  const [deals, setDeals] = useState<any[]>([])
  const [users, setUsers] = useState<any[]>([])
  const [submitting, setSubmitting] = useState(false)
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    type: "CALL",
    status: "PENDING",
    priority: "MEDIUM",
    due_date: "",
    client_id: "",
    carrier_id: "",
    contact_id: "",
    deal_id: "",
    assignee_id: user?.id || "",
  })

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login")
      return
    }
    loadData()
    loadRefData()
  }, [isAuthenticated, router, page, view, filters])

  const loadData = async () => {
    try {
      setLoading(true)
      const params: any = { page, page_size: pageSize, ...filters }
      const data = view === "my" ? await api.getMyTasks(params) : await api.getTasks(params)
      setTasks(data.items || [])
      setTotal(data.total || 0)
    } catch (error) {
      console.error("Failed to load tasks:", error)
    } finally {
      setLoading(false)
    }
  }

  const loadRefData = async () => {
    try {
      const [clientsData, carriersData, contactsData, dealsData] = await Promise.all([
        api.getClients({ page_size: 100, is_active: true }),
        api.getCarriers({ page_size: 100, is_active: true }),
        api.getContacts({ page_size: 100 }),
        api.getDeals({ page_size: 100, stage: "PROPOSAL,NEGOTIATION" }),
      ])
      setClients(clientsData.items || [])
      setCarriers(carriersData.items || [])
      setContacts(contactsData.items || [])
      setDeals(dealsData.items || [])
    } catch (error) {
      console.error("Failed to load ref data:", error)
    }
  }

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "URGENT": return "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
      case "HIGH": return "bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400"
      case "MEDIUM": return "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400"
      case "LOW": return "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
      default: return "bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300"
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload = {
        ...formData,
        due_date: formData.due_date || null,
      }
      if (editingTask) {
        await api.updateTask(editingTask.id, payload)
      } else {
        await api.createTask(payload)
      }
      setShowModal(false)
      resetForm()
      loadData()
    } catch (error) {
      console.error("Failed to save task:", error)
      alert("Nie udało się zapisać zadania")
    } finally {
      setSubmitting(false)
    }
  }

  const handleComplete = async (id: string) => {
    try {
      await api.completeTask(id)
      loadData()
    } catch (error) {
      console.error("Failed to complete task:", error)
      alert("Nie udało się ukończyć zadania")
    }
  }

  const handleEdit = (task: any) => {
    setEditingTask(task)
    setFormData({
      title: task.title,
      description: task.description || "",
      type: task.type,
      status: task.status,
      priority: task.priority,
      due_date: task.due_date ? task.due_date.split("T")[0] : "",
      client_id: task.client_id || "",
      carrier_id: task.carrier_id || "",
      contact_id: task.contact_id || "",
      deal_id: task.deal_id || "",
      assignee_id: task.assignee_id,
    })
    setShowModal(true)
  }

  const handleDelete = async (id: string) => {
    if (!confirm("Czy na pewno usunąć to zadanie?")) return
    try {
      await api.deleteTask(id)
      loadData()
    } catch (error) {
      console.error("Failed to delete task:", error)
      alert("Nie udało się usunąć zadania")
    }
  }

  const resetForm = () => {
    setEditingTask(null)
    setFormData({
      title: "",
      description: "",
      type: "CALL",
      status: "PENDING",
      priority: "MEDIUM",
      due_date: "",
      client_id: "",
      carrier_id: "",
      contact_id: "",
      deal_id: "",
      assignee_id: user?.id || "",
    })
  }

  const openModal = () => {
    resetForm()
    setShowModal(true)
  }

  const isOverdue = (task: any) => {
    if (!task.due_date || task.status === "COMPLETED") return false
    return new Date(task.due_date) < new Date()
  }

  if (!isAuthenticated) return null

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
                item.href === "/tasks" ? "bg-primary-50 text-primary-600 dark:bg-primary-900/20" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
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
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Zadania i Follow-up</h2>
              <span className="badge badge-gray">{total} zadań</span>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setView("my")}
                className={cn("px-3 py-1.5 rounded-lg text-sm", view === "my" ? "bg-primary-100 text-primary-700" : "text-slate-600 hover:bg-slate-100")}
              >
                Moje
              </button>
              <button
                onClick={() => setView("all")}
                className={cn("px-3 py-1.5 rounded-lg text-sm", view === "all" ? "bg-primary-100 text-primary-700" : "text-slate-600 hover:bg-slate-100")}
              >
                Wszystkie
              </button>
              <button onClick={openModal} className="btn-primary">
                <Plus className="h-4 w-4 mr-2" />
                Nowe zadanie
              </button>
            </div>
          </div>
        </header>

        <div className="p-6 space-y-6">
          {/* Filters */}
          <div className="card p-4">
            <div className="flex flex-wrap gap-4">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Szukaj w tytułach..."
                  value={filters.search}
                  onChange={(e) => setFilters({ ...filters, search: e.target.value })}
                  className="input pl-10"
                />
              </div>
              <select value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })} className="input w-[160px]">
                {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
              <select value={filters.priority} onChange={(e) => setFilters({ ...filters, priority: e.target.value })} className="input w-[160px]">
                {PRIORITY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
              <select value={filters.type} onChange={(e) => setFilters({ ...filters, type: e.target.value })} className="input w-[160px]">
                {TYPE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </div>
          </div>

          {/* Tasks Table */}
          <div className="card">
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Tytuł</th>
                    <th>Typ</th>
                    <th>Priorytet</th>
                    <th>Status</th>
                    <th>Termin</th>
                    <th>Przydzielony</th>
                    <th>Powiązanie</th>
                    <th className="text-right">Akcje</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8">
                        <Loader2 className="h-6 w-6 animate-spin mx-auto text-primary-600" />
                      </td>
                    </tr>
                  ) : tasks.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8 text-slate-500 dark:text-slate-400">
                        Brak zadań. Kliknij "Nowe zadanie" aby dodać.
                      </td>
                    </tr>
                  ) : (
                    tasks.map((task) => (
                      <tr key={task.id} className={cn(isOverdue(task) && task.status !== "COMPLETED", "bg-red-50 dark:bg-red-900/10")}>
                        <td className="font-medium">{task.title}</td>
                        <td>
                          <span className="badge badge-info">{task.type}</span>
                        </td>
                        <td>
                          <span className={cn("badge", getPriorityColor(task.priority))}>{task.priority}</span>
                        </td>
                        <td>
                          <span className={cn("badge", getStatusColor(task.status))}>{getStatusLabel(task.status)}</span>
                        </td>
                        <td className={cn(isOverdue(task) && task.status !== "COMPLETED", "text-red-600 font-medium")}>
                          {task.due_date ? formatDate(task.due_date) : "—"}
                          {isOverdue(task) && task.status !== "COMPLETED" && <span className="ml-1 text-xs">(przeterminowane)</span>}
                        </td>
                        <td>{task.assignee?.name || task.assignee?.email || "—"}</td>
                        <td className="text-sm text-slate-500">
                          {task.client?.name && <span className="mr-2"><Building className="h-3 w-3 inline mr-1" />{task.client.name}</span>}
                          {task.carrier?.name && <span className="mr-2"><Truck className="h-3 w-3 inline mr-1" />{task.carrier.name}</span>}
                          {task.deal?.deal_number && <span className="mr-2"><Flag className="h-3 w-3 inline mr-1" />{task.deal.deal_number}</span>}
                          {!task.client && !task.carrier && !task.deal && <span>—</span>}
                        </td>
                        <td className="text-right">
                          <div className="flex items-center justify-end gap-2">
                            {task.status !== "COMPLETED" && (
                              <button onClick={() => handleComplete(task.id)} className="p-2 text-green-600 hover:text-green-700 rounded" title="Ukończ">
                                <CheckCircle className="h-4 w-4" />
                              </button>
                            )}
                            <button onClick={() => handleEdit(task)} className="p-2 text-slate-500 hover:text-slate-700 rounded" title="Edytuj">
                              <Edit className="h-4 w-4" />
                            </button>
                            <button onClick={() => handleDelete(task.id)} className="p-2 text-slate-500 hover:text-red-600 rounded" title="Usuń">
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {total > pageSize && (
              <div className="flex items-center justify-between p-4 border-t border-slate-200 dark:border-dark-border">
                <span className="text-sm text-slate-500">Strona {page} z {Math.ceil(total / pageSize)} — {total} wyników</span>
                <div className="flex gap-2">
                  <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1 || loading} className="btn-secondary text-sm">Poprzednia</button>
                  <button onClick={() => setPage(p => Math.min(Math.ceil(total / pageSize), p + 1))} disabled={page === Math.ceil(total / pageSize) || loading} className="btn-secondary text-sm">Następna</button>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-dark-card rounded-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-200 dark:border-dark-border flex justify-between items-center">
              <h3 className="text-lg font-semibold">{editingTask ? "Edytuj zadanie" : "Nowe zadanie"}</h3>
              <button onClick={() => { setShowModal(false); resetForm(); }} className="text-slate-500 hover:text-slate-700">×</button>
            </div>
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div>
                <label className="label">Tytuł *</label>
                <input type="text" value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} className="input" required />
              </div>
              <div>
                <label className="label">Opis</label>
                <textarea value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})} className="input min-h-[80px]" rows={3} />
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="label">Typ</label>
                  <select value={formData.type} onChange={e => setFormData({...formData, type: e.target.value})} className="input">
                    {TYPE_OPTIONS.filter(o => o.value).map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Status</label>
                  <select value={formData.status} onChange={e => setFormData({...formData, status: e.target.value})} className="input">
                    {STATUS_OPTIONS.filter(o => o.value).map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Priorytet</label>
                  <select value={formData.priority} onChange={e => setFormData({...formData, priority: e.target.value})} className="input">
                    {PRIORITY_OPTIONS.filter(o => o.value).map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
              </div>
              <div>
                <label className="label">Termin wykonania</label>
                <input type="date" value={formData.due_date} onChange={e => setFormData({...formData, due_date: e.target.value})} className="input" />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Klient</label>
                  <select value={formData.client_id} onChange={e => setFormData({...formData, client_id: e.target.value})} className="input">
                    <option value="">—</option>
                    {clients.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Przewoźnik</label>
                  <select value={formData.carrier_id} onChange={e => setFormData({...formData, carrier_id: e.target.value})} className="input">
                    <option value="">—</option>
                    {carriers.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Kontakt</label>
                  <select value={formData.contact_id} onChange={e => setFormData({...formData, contact_id: e.target.value})} className="input">
                    <option value="">—</option>
                    {contacts.map(c => <option key={c.id} value={c.id}>{c.first_name} {c.last_name} ({c.client?.name || c.carrier?.name})</option>)}
                  </select>
                </div>
                <div>
                  <label className="label">Oferta</label>
                  <select value={formData.deal_id} onChange={e => setFormData({...formData, deal_id: e.target.value})} className="input">
                    <option value="">—</option>
                    {deals.map(d => <option key={d.id} value={d.id}>{d.deal_number} - {d.title}</option>)}
                  </select>
                </div>
              </div>
              <div>
                <label className="label">Przydzielony *</label>
                <select value={formData.assignee_id} onChange={e => setFormData({...formData, assignee_id: e.target.value})} className="input" required>
                  <option value="">— Wybierz —</option>
                  {users.map(u => <option key={u.id} value={u.id}>{u.name || u.email}</option>)}
                </select>
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t border-slate-200 dark:border-dark-border">
                <button type="button" onClick={() => { setShowModal(false); resetForm(); }} className="btn-secondary">Anuluj</button>
                <button type="submit" disabled={submitting} className="btn-primary">{submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : (editingTask ? "Zapisz zmiany" : "Utwórz zadanie")}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

import { TrendingUp, Package, Users, Truck as TruckIcon, MapPin, DollarSign, Clock, Search } from "lucide-react"