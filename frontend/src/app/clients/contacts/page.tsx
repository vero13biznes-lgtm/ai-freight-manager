"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { formatDate, cn } from "@/lib/utils"
import {
  Plus,
  Search,
  Mail,
  Phone,
  User,
  Building,
  Truck,
  MoreHorizontal,
  Edit,
  Trash2,
  ChevronDown,
  Filter,
  Loader2,
} from "lucide-react"

export default function ContactsPage() {
  const router = useRouter()
  const { isAuthenticated, user } = useAuthStore()

  const [contacts, setContacts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [search, setSearch] = useState("")
  const [filterClient, setFilterClient] = useState("")
  const [filterCarrier, setFilterCarrier] = useState("")
  const [showModal, setShowModal] = useState(false)
  const [editingContact, setEditingContact] = useState<any>(null)
  const [formData, setFormData] = useState({
    first_name: "",
    last_name: "",
    position: "",
    email: "",
    phone: "",
    mobile: "",
    is_primary: false,
    department: "",
    notes: "",
    client_id: "",
    carrier_id: "",
  })
  const [clients, setClients] = useState<any[]>([])
  const [carriers, setCarriers] = useState<any[]>([])
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login")
      return
    }
    loadData()
    loadClientsAndCarriers()
  }, [isAuthenticated, router, page, search, filterClient, filterCarrier])

  const loadData = async () => {
    try {
      setLoading(true)
      const params: any = { page, page_size: pageSize }
      if (search) params.search = search
      if (filterClient) params.client_id = filterClient
      if (filterCarrier) params.carrier_id = filterCarrier

      const data = await api.getContacts(params)
      setContacts(data.items || [])
      setTotal(data.total || 0)
    } catch (error) {
      console.error("Failed to load contacts:", error)
    } finally {
      setLoading(false)
    }
  }

  const loadClientsAndCarriers = async () => {
    try {
      const [clientsData, carriersData] = await Promise.all([
        api.getClients({ page_size: 100, is_active: true }),
        api.getCarriers({ page_size: 100, is_active: true }),
      ])
      setClients(clientsData.items || [])
      setCarriers(carriersData.items || [])
    } catch (error) {
      console.error("Failed to load clients/carriers:", error)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      if (editingContact) {
        await api.updateContact(editingContact.id, formData)
      } else {
        await api.createContact(formData)
      }
      setShowModal(false)
      resetForm()
      loadData()
    } catch (error) {
      console.error("Failed to save contact:", error)
      alert("Nie udało się zapisać kontaktu")
    } finally {
      setSubmitting(false)
    }
  }

  const handleEdit = (contact: any) => {
    setEditingContact(contact)
    setFormData({
      first_name: contact.first_name,
      last_name: contact.last_name,
      position: contact.position || "",
      email: contact.email || "",
      phone: contact.phone || "",
      mobile: contact.mobile || "",
      is_primary: contact.is_primary,
      department: contact.department || "",
      notes: contact.notes || "",
      client_id: contact.client_id || "",
      carrier_id: contact.carrier_id || "",
    })
    setShowModal(true)
  }

  const handleDelete = async (id: string) => {
    if (!confirm("Czy na pewno usunąć ten kontakt?")) return
    try {
      await api.deleteContact(id)
      loadData()
    } catch (error) {
      console.error("Failed to delete contact:", error)
      alert("Nie udało się usunąć kontaktu")
    }
  }

  const resetForm = () => {
    setEditingContact(null)
    setFormData({
      first_name: "",
      last_name: "",
      position: "",
      email: "",
      phone: "",
      mobile: "",
      is_primary: false,
      department: "",
      notes: "",
      client_id: "",
      carrier_id: "",
    })
  }

  const openModal = () => {
    resetForm()
    setShowModal(true)
  }

  if (!isAuthenticated) return null

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-dark-bg">
      {/* Sidebar - same as dashboard */}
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
                item.href === "/clients" ? "bg-primary-50 text-primary-600 dark:bg-primary-900/20" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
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
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Kontakty</h2>
              <span className="badge badge-gray">{total} kontaktów</span>
            </div>
            <button onClick={openModal} className="btn-primary">
              <Plus className="h-4 w-4 mr-2" />
              Nowy kontakt
            </button>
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
                  placeholder="Szukaj po imieniu, nazwisku, email, telefon..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="input pl-10"
                />
              </div>
              <select
                value={filterClient}
                onChange={(e) => setFilterClient(e.target.value)}
                className="input w-[200px]"
              >
                <option value="">Wszyscy klienci</option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
              <select
                value={filterCarrier}
                onChange={(e) => setFilterCarrier(e.target.value)}
                className="input w-[200px]"
              >
                <option value="">Wszyscy przewoźnicy</option>
                {carriers.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Contacts Table */}
          <div className="card">
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Imię i nazwisko</th>
                    <th>Stanowisko</th>
                    <th>Email</th>
                    <th>Telefon</th>
                    <th>Klient / Przewoźnik</th>
                    <th>Główny</th>
                    <th className="text-right">Akcje</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan={7} className="text-center py-8">
                        <Loader2 className="h-6 w-6 animate-spin mx-auto text-primary-600" />
                      </td>
                    </tr>
                  ) : contacts.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="text-center py-8 text-slate-500 dark:text-slate-400">
                        Brak kontaktów. Kliknij "Nowy kontakt" aby dodać.
                      </td>
                    </tr>
                  ) : (
                    contacts.map((contact) => (
                      <tr key={contact.id}>
                        <td className="font-medium">{contact.first_name} {contact.last_name}</td>
                        <td>{contact.position || "-"}</td>
                        <td>
                          {contact.email ? (
                            <a href={`mailto:${contact.email}`} className="text-primary-600 hover:underline">
                              {contact.email}
                            </a>
                          ) : "-"}
                        </td>
                        <td>{contact.phone || contact.mobile || "-"}</td>
                        <td>
                          {contact.client && (
                            <Link href={`/clients/${contact.client.id}`} className="text-primary-600 hover:underline">
                              <Building className="h-3 w-3 inline mr-1" />
                              {contact.client.name}
                            </Link>
                          )}
                          {contact.carrier && (
                            <Link href={`/carriers/${contact.carrier.id}`} className="text-primary-600 hover:underline">
                              <Truck className="h-3 w-3 inline mr-1" />
                              {contact.carrier.name}
                            </Link>
                          )}
                          {!contact.client && !contact.carrier && <span className="text-slate-400">-</span>}
                        </td>
                        <td>
                          {contact.is_primary && <span className="badge badge-success">Tak</span>}
                        </td>
                        <td className="text-right">
                          <div className="flex items-center justify-end gap-2">
                            <button
                              onClick={() => handleEdit(contact)}
                              className="p-2 text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 rounded transition-colors"
                              title="Edytuj"
                            >
                              <Edit className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => handleDelete(contact.id)}
                              className="p-2 text-slate-500 hover:text-red-600 dark:hover:text-red-400 rounded transition-colors"
                              title="Usuń"
                            >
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

            {/* Pagination */}
            {total > pageSize && (
              <div className="flex items-center justify-between p-4 border-t border-slate-200 dark:border-dark-border">
                <span className="text-sm text-slate-500 dark:text-slate-400">
                  Strona {page} z {Math.ceil(total / pageSize)} — {total} wyników
                </span>
                <div className="flex gap-2">
                  <button
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1 || loading}
                    className="btn-secondary text-sm"
                  >
                    Poprzednia
                  </button>
                  <button
                    onClick={() => setPage((p) => Math.min(Math.ceil(total / pageSize), p + 1))}
                    disabled={page === Math.ceil(total / pageSize) || loading}
                    className="btn-secondary text-sm"
                  >
                    Następna
                  </button>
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
              <h3 className="text-lg font-semibold">{editingContact ? "Edytuj kontakt" : "Nowy kontakt"}</h3>
              <button onClick={() => { setShowModal(false); resetForm(); }} className="text-slate-500 hover:text-slate-700">×</button>
            </div>
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Imię *</label>
                  <input
                    type="text"
                    value={formData.first_name}
                    onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
                    className="input"
                    required
                  />
                </div>
                <div>
                  <label className="label">Nazwisko *</label>
                  <input
                    type="text"
                    value={formData.last_name}
                    onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
                    className="input"
                    required
                  />
                </div>
                <div>
                  <label className="label">Stanowisko</label>
                  <input
                    type="text"
                    value={formData.position}
                    onChange={(e) => setFormData({ ...formData, position: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Dział</label>
                  <input
                    type="text"
                    value={formData.department}
                    onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Email</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Telefon</label>
                  <input
                    type="tel"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Komórka</label>
                  <input
                    type="tel"
                    value={formData.mobile}
                    onChange={(e) => setFormData({ ...formData, mobile: e.target.value })}
                    className="input"
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Klient</label>
                  <select
                    value={formData.client_id}
                    onChange={(e) => setFormData({ ...formData, client_id: e.target.value, carrier_id: "" })}
                    className="input"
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
                    onChange={(e) => setFormData({ ...formData, carrier_id: e.target.value, client_id: "" })}
                    className="input"
                  >
                    <option value="">— Wybierz przewoźnika —</option>
                    {carriers.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="is_primary"
                  checked={formData.is_primary}
                  onChange={(e) => setFormData({ ...formData, is_primary: e.target.checked })}
                  className="rounded border-slate-300 text-primary-600 focus:ring-primary-500"
                />
                <label htmlFor="is_primary" className="text-sm">Osoba kontaktowa główna</label>
              </div>

              <div>
                <label className="label">Notatki</label>
                <textarea
                  value={formData.notes}
                  onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                  className="input min-h-[80px]"
                  rows={3}
                />
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-slate-200 dark:border-dark-border">
                <button type="button" onClick={() => { setShowModal(false); resetForm(); }} className="btn-secondary">
                  Anuluj
                </button>
                <button type="submit" disabled={submitting} className="btn-primary">
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : (editingContact ? "Zapisz zmiany" : "Utwórz kontakt")}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

// Need to import the icons used in sidebar
import { TrendingUp, Package, Users, Truck as TruckIcon, MapPin, DollarSign, Clock } from "lucide-react"