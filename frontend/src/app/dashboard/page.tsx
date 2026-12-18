"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { formatCurrency, formatNumber, getStatusColor, getStatusLabel } from "@/lib/utils"
import {
  Truck,
  Users,
  DollarSign,
  TrendingUp,
  AlertTriangle,
  Clock,
  MapPin,
  Package,
  ArrowRight,
  RefreshCw,
  Plus,
  Search,
  Filter,
  MoreHorizontal,
} from "lucide-react"

export default function DashboardPage() {
  const router = useRouter()
  const { user, isAuthenticated, logout } = useAuthStore()

  const [kpis, setKpis] = useState<any>(null)
  const [topClients, setTopClients] = useState<any[]>([])
  const [topRoutes, setTopRoutes] = useState<any[]>([])
  const [alerts, setAlerts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<"overview" | "orders" | "fleet" | "finance">("overview")

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login")
      return
    }
    loadData()
  }, [isAuthenticated, router])

  const loadData = async () => {
    try {
      setLoading(true)
      const [kpisData, clientsData, routesData, alertsData] = await Promise.all([
        api.getKpis(30),
        api.getTopClients(5, 30),
        api.getTopRoutes(5, 30),
        api.getAlerts(),
      ])
      setKpis(kpisData)
      setTopClients(clientsData.items || [])
      setTopRoutes(routesData.items || [])
      setAlerts(alertsData.items || [])
    } catch (error) {
      console.error("Failed to load dashboard data:", error)
    } finally {
      setLoading(false)
    }
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-dark-bg">
      {/* Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-50 w-64 bg-white dark:bg-dark-card border-r border-slate-200 dark:border-dark-border transform transition-transform duration-300 lg:translate-x-0">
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
                activeTab === item.href.replace("/", "") ? "bg-primary-50 text-primary-600 dark:bg-primary-900/20" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-slate-200 dark:border-dark-border">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-slate-900 dark:text-white truncate">{user?.name || user?.email}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">{user?.tenant_name}</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2 text-sm text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 rounded-lg transition-colors"
          >
            <ArrowRight className="h-5 w-5" />
            Wyloguj
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="lg:pl-64 min-h-screen">
        {/* Header */}
        <header className="sticky top-0 z-40 h-16 bg-white dark:bg-dark-card border-b border-slate-200 dark:border-dark-border">
          <div className="flex h-full items-center justify-between px-6">
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Dashboard</h2>
            <div className="flex items-center gap-4">
              <button
                onClick={loadData}
                disabled={loading}
                className="btn-secondary"
              >
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
                Odśwież
              </button>
            </div>
          </div>
        </header>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Alerts */}
          {alerts.length > 0 && (
            <div className="rounded-lg border border-yellow-200 bg-yellow-50 dark:bg-yellow-900/20 dark:border-yellow-800 p-4">
              <div className="flex items-center gap-2 text-yellow-800 dark:text-yellow-200 mb-2">
                <AlertTriangle className="h-5 w-5" />
                <span className="font-medium">Alerty systemowe</span>
              </div>
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {alerts.slice(0, 4).map((alert, i) => (
                  <div key={i} className="text-sm text-yellow-700 dark:text-yellow-300">
                    {alert.message}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KPICard
              title="Zlecenia (30 dni)"
              value={kpis?.orders?.total || 0}
              icon={Package}
              color="blue"
            />
            <KPICard
              title="Zrealizowane"
              value={kpis?.orders?.completed || 0}
              icon={TrendingUp}
              color="green"
            />
            <KPICard
              title="W toku"
              value={kpis?.orders?.active || 0}
              icon={Clock}
              color="yellow"
            />
            <KPICard
              title="Zagrożone"
              value={kpis?.orders?.at_risk || 0}
              icon={AlertTriangle}
              color="red"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KPICard
              title="Przychód (30 dni)"
              value={formatCurrency(kpis?.financial?.revenue || 0)}
              icon={DollarSign}
              color="green"
            />
            <KPICard
              title="Marża"
              value={formatCurrency(kpis?.financial?.margin || 0)}
              icon={TrendingUp}
              color="blue"
            />
            <KPICard
              title="Śr. marża"
              value={`${(kpis?.financial?.avg_margin_pct || 0).toFixed(1)}%`}
              icon={TrendingUp}
              color="purple"
            />
            <KPICard
              title="Akcje AI"
              value={formatNumber(kpis?.ai?.actions_count || 0)}
              icon={Package}
              color="orange"
            />
          </div>

          {/* Fleet Overview */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KPICard
              title="Pojazdy"
              value={kpis?.fleet?.vehicles || 0}
              icon={Truck}
              color="indigo"
            />
            <KPICard
              title="Dostępni kierowcy"
              value={kpis?.fleet?.available_drivers || 0}
              icon={Users}
              color="teal"
            />
          </div>

          {/* Top Clients & Routes */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card title="Top klienci (marża)" icon={Users}>
              <div className="space-y-3">
                {topClients.length === 0 ? (
                  <p className="text-slate-500 dark:text-slate-400 text-center py-4">Brak danych</p>
                ) : (
                  topClients.map((client, i) => (
                    <div key={i} className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className="text-sm font-medium text-slate-500 dark:text-slate-400">{i + 1}.</span>
                        <span className="font-medium">{client.client?.name || "Nieznany"}</span>
                      </div>
                      <div className="text-right">
                        <p className="font-semibold text-green-600 dark:text-green-400">
                          {formatCurrency(client.margin || 0)}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {client.orders} zlec. • {formatCurrency(client.revenue || 0)} przychód
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>

            <Card title="Najbardziej opłacalne trasy" icon={MapPin}>
              <div className="space-y-3">
                {topRoutes.length === 0 ? (
                  <p className="text-slate-500 dark:text-slate-400 text-center py-4">Brak danych</p>
                ) : (
                  topRoutes.map((route, i) => (
                    <div key={i} className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className="text-sm font-medium text-slate-500 dark:text-slate-400">{i + 1}.</span>
                        <span className="font-medium">{route.route}</span>
                      </div>
                      <div className="text-right">
                        <p className="font-semibold text-green-600 dark:text-green-400">
                          {formatCurrency(route.margin || 0)}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {route.orders} zlec. • {formatNumber(route.total_km || 0)} km
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>
          </div>

          {/* Quick Actions */}
          <Card title="Szybkie akcje" icon={Plus}>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <QuickAction
                label="Nowe zlecenie"
                icon={Package}
                href="/orders/new"
                color="blue"
              />
              <QuickAction
                label="Nowy klient"
                icon={Users}
                href="/clients/new"
                color="green"
              />
              <QuickAction
                label="Nowy przewoźnik"
                icon={Truck}
                href="/carriers/new"
                color="indigo"
              />
              <QuickAction
                label="Nowy pojazd"
                icon={Truck}
                href="/fleet/vehicles/new"
                color="purple"
              />
            </div>
          </Card>
        </div>
      </main>
    </div>
  )
}

function KPICard({ title, value, icon: Icon, color }: { title: string; value: string | number; icon: any; color: string }) {
  const colors = {
    blue: "bg-blue-500/10 text-blue-600 dark:text-blue-400",
    green: "bg-green-500/10 text-green-600 dark:text-green-400",
    yellow: "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400",
    red: "bg-red-500/10 text-red-600 dark:text-red-400",
    purple: "bg-purple-500/10 text-purple-600 dark:text-purple-400",
    orange: "bg-orange-500/10 text-orange-600 dark:text-orange-400",
    indigo: "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400",
    teal: "bg-teal-500/10 text-teal-600 dark:text-teal-400",
  }

  return (
    <div className="card p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500 dark:text-slate-400">{title}</p>
          <p className="text-3xl font-bold text-slate-900 dark:text-white mt-1">{value}</p>
        </div>
        <div className={`p-3 rounded-xl ${colors[color as keyof typeof colors] || colors.blue}`}>
          <Icon className="h-6 w-6" />
        </div>
      </div>
    </div>
  )
}

function Card({ title, icon: Icon, children }: { title: string; icon: any; children: React.ReactNode }) {
  return (
    <div className="card p-6">
      <div className="flex items-center gap-2 mb-4">
        <Icon className="h-5 w-5 text-slate-500" />
        <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{title}</h3>
      </div>
      {children}
    </div>
  )
}

function QuickAction({ label, icon: Icon, href, color }: { label: string; icon: any; href: string; color: string }) {
  const colors = {
    blue: "bg-blue-500/10 text-blue-600 dark:text-blue-400 hover:bg-blue-500/20",
    green: "bg-green-500/10 text-green-600 dark:text-green-400 hover:bg-green-500/20",
    indigo: "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-500/20",
    purple: "bg-purple-500/10 text-purple-600 dark:text-purple-400 hover:bg-purple-500/20",
  }

  return (
    <Link
      href={href}
      className={`card p-6 flex flex-col items-center text-center gap-3 transition-colors ${colors[color as keyof typeof colors] || colors.blue}`}
    >
      <Icon className="h-8 w-8" />
      <span className="font-medium">{label}</span>
    </Link>
  )
}