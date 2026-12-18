"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { formatCurrency, formatDate, cn } from "@/lib/utils"
import {
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  DollarSign,
  Calendar,
  MapPin,
  Package,
  Truck,
  Users,
  MoreHorizontal,
  Edit,
  Trash2,
  ArrowRight,
  Loader2,
  GripVertical,
} from "lucide-react"

const STAGES = [
  { key: "NEW", label: "Nowa", color: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300" },
  { key: "QUALIFIED", label: "Skwalifikowana", color: "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400" },
  { key: "PROPOSAL", label: "Oferta wysłana", color: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400" },
  { key: "NEGOTIATION", label: "Negocjacje", color: "bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400" },
  { key: "WON", label: "Wygrana", color: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400" },
  { key: "LOST", label: "Przegrana", color: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400" },
]

export default function DealsPage() {
  const router = useRouter()
  const { isAuthenticated } = useAuthStore()

  const [deals, setDeals] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [view, setView] = useState<"kanban" | "list">("kanban")
  const [showModal, setShowModal] = useState(false)
  const [editingDeal, setEditingDeal] = useState<any>(null)
  const [clients, setClients] = useState<any[]>([])
  const [carriers, setCarriers] = useState<any[]>([])
  const [users, setUsers] = useState<any[]>([])
  const [submitting, setSubmitting] = useState(false)
  const [formData, setFormData] = useState({
    title: "",
    stage: "NEW",
    probability: 10,
    value: 0,
    currency: "PLN",
    expected_close_date: "",
    load_type: "FTL",
    weight_kg: "",
    pallets_count: "",
    pickup_city: "",
    pickup_country: "PL",
    delivery_city: "",
    delivery_country: "PL",
    pickup_date: "",
    delivery_date: "",
    client_id: "",
    carrier_id: "",
    assigned_user_id: "",
  })

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login")
      return
    }
    loadData()
    loadRefData()
  }, [isAuthenticated, router])

  const loadData = async () => {
    try {
      setLoading(true)
      if (view === "kanban") {
        const data = await api.getDealsKanban()
        // Flatten for easier handling
        const allDeals = Object.values(data.columns).flat()
        setDeals(allDeals)
      } else {
        const data = await api.getDeals({ page_size: 100 })
        setDeals(data.items || [])
      }
    } catch (error) {
      console.error("Failed to load deals:", error)
    } finally {
      setLoading(false)
    }
  }

  const loadRefData = async () => {
    try {
      const [clientsData, carriersData, usersData] = await Promise.all([
        api.getClients({ page_size: 100, is_active: true }),
        api.getCarriers({ page_size: 100, is_active: true }),
        api.getTenantsUsers?.() || Promise.resolve({ items: [] }),
      ])
      setClients(clientsData.items || [])
      setCarriers(carriersData.items || [])
    } catch (error) {
      console.error("Failed to load ref data:", error)
    }
  }

  const getStageConfig = (stage: string) => STAGES.find(s => s.key === stage) || STAGES[0]

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload = {
        ...formData,
        value: parseFloat(formData.value),
        probability: parseInt(formData.probability),
        weight_kg: formData.weight_kg ? parseInt(formData.weight_kg) : null,
        pallets_count: formData.pallets_count ? parseInt(formData.pallets_count) : null,
        expected_close_date: formData.expected_close_date || null,
        pickup_date: formData.pickup_date || null,
        delivery_date: formData.delivery_date || null,
      }
      if (editingDeal) {
        await api.updateDeal(editingDeal.id, payload)
      } else {
        await api.createDeal(payload)
      }
      setShowModal(false)
      resetForm()
      loadData()
    } catch (error) {
      console.error("Failed to save deal:", error)
      alert("Nie udało się zapisać oferty")
    } finally {
      setSubmitting(false)
    }
  }

  const handleEdit = (deal: any) => {
    setEditingDeal(deal)
    setFormData({
      title: deal.title,
      stage: deal.stage,
      probability: deal.probability,
      value: deal.value,
      currency: deal.currency,
      expected_close_date: deal.expected_close_date ? deal.expected_close_date.split("T")[0] : "",
      load_type: deal.load_type || "FTL",
      weight_kg: deal.weight_kg || "",
      pallets_count: deal.pallets_count || "",
      pickup_city: deal.pickup_city || "",
      pickup_country: deal.pickup_country || "PL",
      delivery_city: deal.delivery_city || "",
      delivery_country: deal.delivery_country || "PL",
      pickup_date: deal.pickup_date ? deal.pickup_date.split("T")[0] : "",
      delivery_date: deal.delivery_date ? deal.delivery_date.split("T")[0] : "",
      client_id: deal.client_id,
      carrier_id: deal.carrier_id || "",
      assigned_user_id: deal.assigned_user_id || "",
    })
    setShowModal(true)
  }

  const handleDelete = async (id: string) => {
    if (!confirm("Czy na pewno usunąć tę ofertę?")) return
    try {
      // No delete endpoint yet, just archive by setting to LOST
      await api.updateDeal(id, { stage: "LOST" })
      loadData()
    } catch (error) {
      console.error("Failed to delete deal:", error)
      alert("Nie udało się usunąć oferty")
    }
  }

  const handleConvert = async (id: string) => {
    if (!confirm("Przekonwertować ofertę na zlecenie?")) return
    try {
      await api.convertDealToOrder(id)
      loadData()
    } catch (error) {
      console.error("Failed to convert deal:", error)
      alert("Nie udało się przekonwertować oferty")
    }
  }

  const resetForm = () => {
    setEditingDeal(null)
    setFormData({
      title: "",
      stage: "NEW",
      probability: 10,
      value: 0,
      currency: "PLN",
      expected_close_date: "",
      load_type: "FTL",
      weight_kg: "",
      pallets_count: "",
      pickup_city: "",
      pickup_country: "PL",
      delivery_city: "",
      delivery_country: "PL",
      pickup_date: "",
      delivery_date: "",
      client_id: "",
      carrier_id: "",
      assigned_user_id: "",
    })
  }

  const openModal = () => {
    resetForm()
    setShowModal(true)
  }

  const kanbanColumns = STAGES.map(stage => ({
    ...stage,
    deals: deals.filter(d => d.stage === stage.key),
  }))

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
                item.href === "/deals" ? "bg-primary-50 text-primary-600 dark:bg-primary-900/20" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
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
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Pipeline ofert</h2>
              <span className="badge badge-gray">{deals.length} ofert</span>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setView("kanban")}
                className={cn("px-3 py-1.5 rounded-lg text-sm", view === "kanban" ? "bg-primary-100 text-primary-700" : "text-slate-600 hover:bg-slate-100")}
              >
                Kanban
              </button>
              <button
                onClick={() => setView("list")}
                className={cn("px-3 py-1.5 rounded-lg text-sm", view === "list" ? "bg-primary-100 text-primary-700" : "text-slate-600 hover:bg-slate-100")}
              >
                Lista
              </button>
              <button onClick={openModal} className="btn-primary">
                <Plus className="h-4 w-4 mr-2" />
                Nowa oferta
              </button>
            </div>
          </div>
        </header>

        <div className="p-6">
          {view === "kanban" ? (
            {/* Kanban View */}
            <div className="flex gap-4 overflow-x-auto pb-4 h-[calc(100vh-200px)]">
              {kanbanColumns.map((column) => (
                <div key={column.key} className="w-80 flex-shrink-0 flex flex-col">
                  <div className={cn("px-4 py-2 rounded-t-lg font-semibold text-sm", column.color)}>
                    <div className="flex items-center justify-between">
                      <span>{column.label}</span>
                      <span className="text-xs font-normal opacity-75">{column.deals.length}</span>
                    </div>
                  </div>
                  <div className={cn("flex-1 p-2 space-y-3 min-h-[400px]", column.key === "NEW" ? "bg-slate-50/50" : "")}>
                    {column.deals.map((deal) => (
                      <DealCard
                        key={deal.id}
                        deal={deal}
                        onEdit={handleEdit}
                        onDelete={handleDelete}
                        onConvert={handleConvert}
                      />
                    })}
                    {column.deals.length === 0 && (
                      <div className="text-center text-slate-400 py-8 text-sm">
                        Brak ofert w tym etapie
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            {/* List View */}
            <div className="card">
              <div className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Numer</th>
                      <th>Tytuł</th>
                      <th>Klient</th>
                      <th>Wartość</th>
                      <th>Etap</th>
                      <th>Prawdopodobieństwo</th>
                      <th>Oczekiwana data</th>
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
                    ) : deals.length === 0 ? (
                      <tr>
                        <td colSpan={8} className="text-center py-8 text-slate-500 dark:text-slate-400">
                          Brak ofert. Kliknij "Nowa oferta" aby dodać.
                        </td>
                      </tr>
                    ) : (
                      deals.map((deal) => (
                        <tr key={deal.id}>
                          <td className="font-mono text-sm">{deal.deal_number}</td>
                          <td className="font-medium">{deal.title}</td>
                          <td>{deal.client?.name || "-"}</td>
                          <td className="font-medium">{formatCurrency(deal.value, deal.currency)}</td>
                          <td>
                            <span className={cn("badge", getStageConfig(deal.stage).color)}>
                              {getStageConfig(deal.stage).label}
                            </span>
                          </td>
                          <td>{deal.probability}%</td>
                          <td>{deal.expected_close_date ? formatDate(deal.expected_close_date) : "-"}</td>
                          <td className="text-right">
                            <div className="flex items-center justify-end gap-2">
                              <button onClick={() => handleEdit(deal)} className="p-2 text-slate-500 hover:text-slate-700 rounded" title="Edytuj">
                                <Edit className="h-4 w-4" />
                              </button>
                              {deal.stage === "WON" && !deal.converted_to_order_id && (
                                <button onClick={() => handleConvert(deal.id)} className="p-2 text-green-600 hover:text-green-700 rounded" title="Konwertuj na zlecenie">
                                  <ArrowRight className="h-4 w-4" />
                                </button>
                              )}
                              <button onClick={() => handleDelete(deal.id)} className="p-2 text-slate-500 hover:text-red-600 rounded" title="Usuń">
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
            </div>
          )}
        </div>
      </main>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-dark-card rounded-xl w-full max-w-3xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-200 dark:border-dark-border flex justify-between items-center">
              <h3 className="text-lg font-semibold">{editingDeal ? "Edytuj ofertę" : "Nowa oferta"}</h3>
              <button onClick={() => { setShowModal(false); resetForm(); }} className="text-slate-500 hover:text-slate-700">×</button>
            </div>
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div>
                <label className="label">Tytuł oferty *</label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="input"
                  required
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="label">Etap</label>
                  <select
                    value={formData.stage}
                    onChange={(e) => setFormData({ ...formData, stage: e.target.value })}
                    className="input"
                  >
                    {STAGES.map(s => (
                      <option key={s.key} value={s.key}>{s.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label">Prawdopodobieństwo (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={formData.probability}
                    onChange={(e) => setFormData({ ...formData, probability: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Waluta</label>
                  <select
                    value={formData.currency}
                    onChange={(e) => setFormData({ ...formData, currency: e.target.value })}
                    className="input"
                  >
                    <option value="PLN">PLN</option>
                    <option value="EUR">EUR</option>
                    <option value="USD">USD</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="label">Wartość *</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={formData.value}
                  onChange={(e) => setFormData({ ...formData, value: e.target.value })}
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="label">Oczekiwana data zamknięcia</label>
                <input
                  type="date"
                  value={formData.expected_close_date}
                  onChange={(e) => setFormData({ ...formData, expected_close_date: e.target.value })}
                  className="input"
                />
              </div>

              <div className="border-t border-slate-200 dark:border-dark-border pt-4">
                <h4 className="font-medium mb-3">Szczegóły transportu</h4>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="label">Typ ładunku</label>
                    <select
                      value={formData.load_type}
                      onChange={(e) => setFormData({ ...formData, load_type: e.target.value })}
                      className="input"
                    >
                      <option value="FTL">FTL (Całopojazdowy)</option>
                      <option value="LTL">LTL (Częściowy)</option>
                      <option value="PALLETS">Palety</option>
                      <option value="REEFER">Schłodnia</option>
                    </select>
                  </div>
                  <div>
                    <label className="label">Waga (kg)</label>
                    <input
                      type="number"
                      value={formData.weight_kg}
                      onChange={(e) => setFormData({ ...formData, weight_kg: e.target.value })}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Liczba palet</label>
                    <input
                      type="number"
                      value={formData.pallets_count}
                      onChange={(e) => setFormData({ ...formData, pallets_count: e.target.value })}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Miasto załadunku</label>
                    <input
                      type="text"
                      value={formData.pickup_city}
                      onChange={(e) => setFormData({ ...formData, pickup_city: e.target.value })}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Miasto rozładunku</label>
                    <input
                      type="text"
                      value={formData.delivery_city}
                      onChange={(e) => setFormData({ ...formData, delivery_city: e.target.value })}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Data załadunku</label>
                    <input
                      type="date"
                      value={formData.pickup_date}
                      onChange={(e) => setFormData({ ...formData, pickup_date: e.target.value })}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Data rozładunku</label>
                    <input
                      type="date"
                      value={formData.delivery_date}
                      onChange={(e) => setFormData({ ...formData, delivery_date: e.target.value })}
                      className="input"
                    />
                  </div>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Klient *</label>
                  <select
                    value={formData.client_id}
                    onChange={(e) => setFormData({ ...formData, client_id: e.target.value })}
                    className="input"
                    required
                  >
                    <option value="">— Wybierz klienta —</option>
                    {clients.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label">Przewoźnik</label>
                  <select
                    value={formData.carrier_id}
                    onChange={(e) => setFormData({ ...formData, carrier_id: e.target.value })}
                    className="input"
                  >
                    <option value="">— Wybierz przewoźnika —</option>
                    {carriers.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-slate-200 dark:border-dark-border">
                <button type="button" onClick={() => { setShowModal(false); resetForm(); }} className="btn-secondary">
                  Anuluj
                </button>
                <button type="submit" disabled={submitting} className="btn-primary">
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : (editingDeal ? "Zapisz zmiany" : "Utwórz ofertę")}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function DealCard({ deal, onEdit, onDelete, onConvert }: any) {
  const stageConfig = STAGES.find(s => s.key === deal.stage) || STAGES[0]

  return (
    <div className="bg-white dark:bg-dark-card border border-slate-200 dark:border-dark-border rounded-lg p-3 shadow-sm hover:shadow-md transition-shadow"
      style={{ borderLeft: `4px solid ${stageConfig.color.replace("bg-", "").replace("text-", "").replace("dark:", "").replace("/30", "").replace("/20", "")}` }}
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <span className="font-mono text-xs text-slate-500">{deal.deal_number}</span>
        <span className={cn("badge text-xs", stageConfig.color)}>{stageConfig.label}</span>
      </div>
      <h4 className="font-medium text-sm mb-1">{deal.title}</h4>
      <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">{deal.client?.name || "Brak klienta"}</p>
      <div className="flex items-center justify-between text-sm">
        <span className="font-semibold">{formatCurrency(deal.value, deal.currency)}</span>
        <span className="text-slate-500">{deal.probability}%</span>
      </div>
      {deal.expected_close_date && (
        <p className="text-xs text-slate-500 mt-1">
          <Calendar className="h-3 w-3 inline mr-1" />
          {formatDate(deal.expected_close_date)}
        </p>
      )}
      <div className="flex gap-1 mt-3 pt-2 border-t border-slate-100 dark:border-dark-border">
        <button onClick={() => onEdit(deal)} className="flex-1 py-1.5 text-xs text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800 rounded" title="Edytuj">
          <Edit className="h-3 w-3 mx-auto" />
        </button>
        {deal.stage === "WON" && !deal.converted_to_order_id && (
          <button onClick={() => onConvert(deal.id)} className="flex-1 py-1.5 text-xs text-green-600 hover:bg-green-50 dark:hover:bg-green-900/20 rounded" title="Konwertuj na zlecenie">
            <ArrowRight className="h-3 w-3 mx-auto" />
          </button>
        )}
        <button onClick={() => onDelete(deal.id)} className="flex-1 py-1.5 text-xs text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800 rounded" title="Usuń">
          <Trash2 className="h-3 w-3 mx-auto" />
        </button>
      </div>
    </div>
  )
}

import { TrendingUp, Package, Users, Truck as TruckIcon, MapPin, DollarSign, Clock, Calendar } from "lucide-react"