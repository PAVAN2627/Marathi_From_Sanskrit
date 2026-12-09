'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowRight, Database, ScrollText, Languages, CheckCircle2, Gauge, Beaker } from 'lucide-react';
import { HeroPathway } from '@/components/hero-pathway';
import { Card, CardContent } from '@/components/ui/card';
import { getAnalyticsDashboard } from '@/services/api';
import type { AnalyticsMetric } from '@/lib/types';

const icons = [Database, Gauge, Languages, ScrollText, CheckCircle2, Beaker];

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<AnalyticsMetric[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalyticsDashboard()
      .then((res) => {
        setMetrics(res.metrics.slice(0, 5));
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-2xl border border-border bg-gradient-to-br from-card via-card to-secondary/40">
        <div
          className="absolute inset-0 opacity-[0.03]"
          style={{
            backgroundImage: 'radial-gradient(circle at 1px 1px, hsl(var(--foreground)) 1px, transparent 0)',
            backgroundSize: '32px 32px',
          }}
        />
        <div className="relative grid lg:grid-cols-2 gap-8 p-6 lg:p-10">
          <div className="flex flex-col justify-center space-y-5">
            <span className="inline-flex w-fit items-center gap-2 rounded-full border border-border bg-card px-3 py-1 text-xs font-medium tracking-widest text-muted-foreground uppercase">
              Computational Historical Linguistics
            </span>
            <h1 className="text-3xl lg:text-4xl font-bold tracking-tight text-foreground leading-tight">
              Reconstruct the Historical
              <br />
              Evolution of Marathi
            </h1>
            <p className="text-base text-muted-foreground leading-relaxed max-w-xl">
              Explore how Sanskrit and Old Indo-Aryan lexical forms evolve across Maharashtri Prakrit and Apabhramsha toward Modern Marathi using executable sound laws (R1–R5), 24D articulatory features, and explainable AI.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href="/reconstruction"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
              >
                Start Reconstruction
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/historical-explorer"
                className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-5 py-2.5 text-sm font-medium text-foreground hover:bg-secondary transition-colors"
              >
                Explore Historical Data
              </Link>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3">
              <div className="flex items-center gap-2 mb-1">
                <Beaker className="h-4 w-4 text-emerald-600" />
                <span className="text-sm font-semibold text-emerald-800">Hybrid Linguistic + Neural Pipeline</span>
              </div>
              <p className="text-xs text-emerald-700 leading-relaxed">
                Live FastAPI service running MOD-01 (Unicode NFC &amp; 24D PanPhon IPA), MOD-02 (FST Sound Laws R1–R5), and MOD-06 (Derivation Auditor).
              </p>
            </div>
          </div>
          <div className="flex items-center justify-center">
            <HeroPathway />
          </div>
        </div>
      </section>

      {/* Live Metrics from Backend */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="section-heading">Live Benchmark &amp; System Metrics</h2>
          <span className="provenance-badge">FastAPI Live</span>
        </div>
        {loading ? (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {[...Array(5)].map((_, i) => (
              <Card key={i} className="h-28 shimmer-bg" />
            ))}
          </div>
        ) : metrics.length === 0 ? (
          <Card>
            <CardContent className="py-6 text-sm text-muted-foreground">
              Backend API is offline. Start FastAPI (`uvicorn backend.main:app --port 8000`) to load live metrics.
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {metrics.map((stat, idx) => {
              const Icon = icons[idx % icons.length];
              return (
                <Card key={stat.label} className="relative hover:shadow-md transition-shadow">
                  <CardContent className="pt-5 pb-4">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-secondary text-muted-foreground">
                        <Icon className="h-4 w-4" />
                      </div>
                      <span className="provenance-badge">Live</span>
                    </div>
                    <div className="text-2xl font-bold tracking-tight text-foreground">
                      {stat.value}
                      {stat.unit}
                    </div>
                    <div className="text-sm text-muted-foreground mt-0.5">{stat.label}</div>
                    <div className="text-[10px] text-muted-foreground/70 mt-1">{stat.description}</div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </section>

      {/* Quick Access */}
      <section className="grid md:grid-cols-3 gap-4">
        {[
          {
            title: 'Transformation Rules',
            desc: 'Inspect formal historical sound-change rules (R1–R5) across OIA, MIA, and NIA.',
            href: '/transformation-rules',
            icon: ScrollText,
          },
          {
            title: 'Lexical Dataset',
            desc: 'Explore aligned Sanskrit–Prakrit–Marathi cognates with CDIAL & Bloch citations.',
            href: '/lexical-dataset',
            icon: Database,
          },
          {
            title: 'Research Analytics',
            desc: 'View CER, PED, P-BLEU, and chrF++ evaluation metrics from the benchmark.',
            href: '/research-analytics',
            icon: Gauge,
          },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <Link key={card.href} href={card.href}>
              <Card className="h-full hover:shadow-md hover:border-primary/20 transition-all cursor-pointer group">
                <CardContent className="pt-6">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary group-hover:bg-primary group-hover:text-primary-foreground transition-colors">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="font-semibold text-foreground">{card.title}</h3>
                  </div>
                  <p className="text-sm text-muted-foreground leading-relaxed">{card.desc}</p>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </section>
    </div>
  );
}
