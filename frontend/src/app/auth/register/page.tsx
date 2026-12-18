"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"
import { api } from "@/lib/api"
import { useAuthStore } from "@/store/auth"
import { Truck, Mail, Lock, User, Building, Eye, EyeOff, Loader2 } from "lucide-react"

const registerSchema = z.object({
  email: z.string().email("Nieprawidłowy adres email"),
  password: z.string().min(8, "Hasło musi mieć min. 8 znaków"),
  confirmPassword: z.string(),
  name: z.string().min(2, "Imię i nazwisko min. 2 znaki"),
  company_name: z.string().min(2, "Nazwa firmy min. 2 znaki"),
  company_slug: z
    .string()
    .min(3, "Skrót firmy min. 3 znaki")
    .max(30, "Maks. 30 znaków")
    .regex(/^[a-z0-9-]+$/, "Tylko małe litery, cyfry i myślniki"),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Hasła nie są identyczne",
  path: ["confirmPassword"],
})

type RegisterForm = z.infer<typeof registerSchema>

export default function RegisterPage() {
  const router = useRouter()
  const { login } = useAuthStore()
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  })

  const onSubmit = async (data: RegisterForm) => {
    setLoading(true)
    setError("")
    try {
      const result = await api.register({
        email: data.email,
        password: data.password,
        name: data.name,
        company_name: data.company_name,
        company_slug: data.company_slug,
      })
      login(result.user, result.access_token)
      router.push("/dashboard")
      router.refresh()
    } catch (err: any) {
      setError(err.response?.data?.detail || "Błąd rejestracji. Spróbuj ponownie.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-dark-bg px-4 py-12">
      <div className="w-full max-w-2xl">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center gap-2 text-2xl font-bold text-primary-600">
            <Truck className="h-8 w-8" />
            AI Freight Manager
          </Link>
          <p className="mt-2 text-slate-500 dark:text-slate-400">Utwórz konto dla swojej firmy spedycyjnej</p>
        </div>

        {/* Register Form */}
        <div className="card p-8">
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white mb-6 text-center">Rejestracja firmy</h2>

          {error && (
            <div className="mb-6 p-4 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label htmlFor="company_name" className="label">Nazwa firmy</label>
                <div className="relative">
                  <Building className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                  <input
                    {...register("company_name")}
                    id="company_name"
                    className="input pl-10"
                    placeholder="Kowalski Trans Sp. z o.o."
                    disabled={loading}
                  />
                </div>
                {errors.company_name && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.company_name.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="company_slug" className="label">Skrót firmy (URL)</label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-sm">ai-freight-manager.vercel.app/</span>
                  <input
                    {...register("company_slug")}
                    id="company_slug"
                    className="input pl-40"
                    placeholder="kowalski-trans"
                    disabled={loading}
                  />
                </div>
                {errors.company_slug && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.company_slug.message}</p>
                )}
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Będzie częścią adresu: ai-freight-manager.vercel.app/twoja-firma
                </p>
              </div>

              <div>
                <label htmlFor="name" className="label">Twoje imię i nazwisko</label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                  <input
                    {...register("name")}
                    id="name"
                    className="input pl-10"
                    placeholder="Jan Kowalski"
                    disabled={loading}
                  />
                </div>
                {errors.name && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.name.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="email" className="label">Email</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                  <input
                    {...register("email")}
                    id="email"
                    type="email"
                    autoComplete="email"
                    className="input pl-10"
                    placeholder="jan@kowalski.pl"
                    disabled={loading}
                  />
                </div>
                {errors.email && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.email.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="password" className="label">Hasło</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                  <input
                    {...register("password")}
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    className="input pl-10 pr-10"
                    placeholder="Min. 8 znaków"
                    disabled={loading}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
                  >
                    {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                  </button>
                </div>
                {errors.password && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.password.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="confirmPassword" className="label">Powtórz hasło</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                  <input
                    {...register("confirmPassword")}
                    id="confirmPassword"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    className="input pl-10"
                    placeholder="••••••••"
                    disabled={loading}
                  />
                </div>
                {errors.confirmPassword && (
                  <p className="mt-1 text-sm text-red-600 dark:text-red-400">{errors.confirmPassword.message}</p>
                )}
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full btn-primary py-3"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <Loader2 className="h-5 w-5 animate-spin" />
                  Tworzenie konta...
                </span>
              ) : (
                "Utwórz konto i firmę"
              )}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
            Masz już konto?{" "}
            <Link href="/auth/login" className="text-primary-600 hover:underline font-medium">
              Zaloguj się
            </Link>
          </div>
        </div>

        {/* Info */}
        <div className="mt-8 p-4 rounded-xl bg-primary-50 dark:bg-primary-900/20 border border-primary-200 dark:border-primary-800">
          <h3 className="font-medium text-primary-800 dark:text-primary-200 mb-2">Co dostajesz po rejestracji:</h3>
          <ul className="text-sm text-primary-700 dark:text-primary-300 space-y-1">
            <li>• Własny system TMS + CRM w chmurze</li>
            <li>• AI asystent do wycen i doboru przewoźników</li>
            <li>• Mapa tras z kosztami paliwa i opłat</li>
            <li>• Panel właściciela z KPI w czasie rzeczywistym</li>
            <li>• Generowanie dokumentów (CMR, zlecenia)</li>
            <li>• 14 dni bezpłatnego testowania</li>
          </ul>
        </div>
      </div>
    </div>
  )
}