import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(amount: number, currency = "PLN"): string {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount)
}

export function formatNumber(num: number): string {
  return new Intl.NumberFormat("pl-PL").format(num)
}

export function formatDate(date: string | Date, options?: Intl.DateTimeFormatOptions): string {
  const d = typeof date === "string" ? new Date(date) : date
  return d.toLocaleDateString("pl-PL", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    ...options,
  })
}

export function formatDateTime(date: string | Date): string {
  return formatDate(date, { hour: "2-digit", minute: "2-digit" })
}

export function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    NEW: "badge-gray",
    QUOTING: "badge-info",
    OFFERED: "badge-info",
    ACCEPTED: "badge-warning",
    ASSIGNED: "badge-primary",
    LOADING: "badge-warning",
    IN_TRANSIT: "badge-info",
    UNLOADING: "badge-warning",
    DELIVERED: "badge-success",
    COMPLETED: "badge-success",
    CANCELLED: "badge-danger",
    DISPUTED: "badge-danger",
  }
  return colors[status] || "badge-gray"
}

export function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    NEW: "Nowe",
    QUOTING: "W wycenie",
    OFFERED: "Zaoferowane",
    ACCEPTED: "Zaakceptowane",
    ASSIGNED: "Przypisane",
    LOADING: "Załadunek",
    IN_TRANSIT: "W drodze",
    UNLOADING: "Rozładunek",
    DELIVERED: "Dostarczone",
    COMPLETED: "Rozliczone",
    CANCELLED: "Anulowane",
    DISPUTED: "Spór",
  }
  return labels[status] || status
}

export function getRoleLabel(role: string): string {
  const labels: Record<string, string> = {
    OWNER: "Właściciel",
    MANAGER: "Kierownik",
    DISPATCHER: "Spedytor",
    DRIVER: "Kierowca",
    ACCOUNTANT: "Księgowość",
    VIEWER: "Podgląd",
  }
  return labels[role] || role
}

export function truncate(str: string, length: number): string {
  if (str.length <= length) return str
  return str.slice(0, length) + "..."
}

export function generateOrderNumber(year: number, sequence: number): string {
  return `ZLE/${year}/${sequence.toString().padStart(5, "0")}`
}

export function calculateMargin(
  clientRate: number,
  carrierRate: number,
  fuelCost: number,
  tollCost: number,
  otherCosts = 0
): { margin: number; marginPct: number } {
  const totalCost = carrierRate + fuelCost + tollCost + otherCosts
  const margin = clientRate - totalCost
  const marginPct = clientRate > 0 ? (margin / clientRate) * 100 : 0
  return { margin, marginPct }
}