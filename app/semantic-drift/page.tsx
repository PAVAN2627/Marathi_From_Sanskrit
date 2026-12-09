'use client';

import React, { useState, useEffect } from 'react';
import { Languages, ArrowDown } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts';
import { getSemanticDashboard } from '@/services/api';
import type { SemanticDashboardPayload } from '@/lib/types';

export default function SemanticDriftPage() {
  const [payload, setPayload] = useState<SemanticDashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSemanticDashboard().then((data) => {
      setPayload(data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading || !payload) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <Languages className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Semantic Drift Analysis (MOD-05)</h1>
        </div>
        <p className="text-sm text-muted-foreground">
          Analyze how word meanings shift across historical stages from Sanskrit to Modern Marathi under InfoNCE alignment.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Semantic Similarity Distribution</CardTitle>
              <span className="provenance-badge">InfoNCE Space</span>
            </div>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={payload.driftDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="range" tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }} />
                <YAxis tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }} />
                <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px', fontSize: '12px' }} />
                <Bar dataKey="count" fill="hsl(var(--accent))" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Semantic Shift Categories</CardTitle>
              <span className="provenance-badge">12,500 Pairs</span>
            </div>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={payload.shiftCategories}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  innerRadius={50}
                  label={(entry) => `${entry.name}: ${entry.value}`}
                  labelLine={false}
                  style={{ fontSize: 11 }}
                >
                  {payload.shiftCategories.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Cognate Meaning Comparison</CardTitle>
            <span className="provenance-badge">MOD-05</span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid md:grid-cols-2 gap-4">
            {payload.analyses.map((a, idx) => (
              <div key={idx} className="rounded-xl border border-border p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="devanagari text-lg font-semibold">{a.sourceWord}</span>
                  <Badge variant="outline">Cosine: {a.similarity.toFixed(2)}</Badge>
                </div>
                <p className="text-xs text-muted-foreground italic">&ldquo;{a.sourceMeaning}&rdquo;</p>
                <ArrowDown className="h-4 w-4 text-muted-foreground" />
                <div className="devanagari text-lg font-semibold text-primary">{a.targetWord}</div>
                <p className="text-xs text-muted-foreground italic">&ldquo;{a.targetMeaning}&rdquo;</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
