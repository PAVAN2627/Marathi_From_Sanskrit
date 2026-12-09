'use client';

import React, { useState, useEffect } from 'react';
import { GitCompare } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
} from 'recharts';
import { getModelMetrics } from '@/services/api';
import type { ModelEvaluation } from '@/lib/types';

export default function ModelComparisonPage() {
  const [models, setModels] = useState<ModelEvaluation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getModelMetrics().then((data) => {
      setModels(data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
      </div>
    );
  }

  const radarData = ['100 - CER', 'P-BLEU', 'chrF++', 'Explainability', 'Articulatory (100 - PED*50)'].map((metric) => {
    const row: Record<string, string | number> = { metric };
    models.forEach((m) => {
      if (metric === '100 - CER') row[m.name] = Number((100 - m.cer).toFixed(2));
      else if (metric === 'P-BLEU') row[m.name] = m.phonemeBleu;
      else if (metric === 'chrF++') row[m.name] = m.chrfPlusPlus;
      else if (metric === 'Explainability') {
        const map: Record<string, number> = { Full: 100, High: 92, Medium: 68, Low: 35 };
        row[m.name] = map[m.explainability] ?? 50;
      } else {
        row[m.name] = Number(Math.max(0, 100 - m.ped * 50).toFixed(2));
      }
    });
    return row;
  });

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <GitCompare className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Model Comparison &amp; Ablation Study</h1>
        </div>
        <p className="text-sm text-muted-foreground">
          IEEE Paper Table IV benchmark on the 1,250-pair held-out test set across symbolic, neural, and hybrid architectures.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Test Set Performance (1,250 Cognate Pairs)</CardTitle>
            <span className="provenance-badge">IEEE Table IV</span>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Model Architecture</TableHead>
                  <TableHead>CER (%) ↓</TableHead>
                  <TableHead>PED ↓</TableHead>
                  <TableHead>P-BLEU ↑</TableHead>
                  <TableHead>chrF++ ↑</TableHead>
                  <TableHead>Explainability</TableHead>
                  <TableHead>Configuration</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {models.map((m, i) => (
                  <TableRow key={m.name} className={i === models.length - 1 ? 'bg-primary/5' : ''}>
                    <TableCell className="font-medium">
                      {m.name}
                      {i === models.length - 1 && <Badge className="ml-2 text-[10px]">Proposed</Badge>}
                    </TableCell>
                    <TableCell className="mono">{m.cer.toFixed(2)}%</TableCell>
                    <TableCell className="mono">{m.ped.toFixed(2)}</TableCell>
                    <TableCell className="mono">{m.phonemeBleu.toFixed(2)}</TableCell>
                    <TableCell className="mono">{m.chrfPlusPlus.toFixed(2)}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">{m.explainability}</Badge>
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">{m.trainingType}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Multi-Metric Radar Profile</CardTitle>
            <span className="provenance-badge">Normalized ↑</span>
          </div>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={360}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="hsl(var(--border))" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }} />
              <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
              {models.length > 0 && (
                <>
                  <Radar name="Rule FST Engine" dataKey={models[0].name} stroke="hsl(var(--chart-3))" fill="hsl(var(--chart-3))" fillOpacity={0.12} />
                  <Radar name="Vanilla Transformer" dataKey={models[2]?.name ?? models[0].name} stroke="hsl(var(--chart-5))" fill="hsl(var(--chart-5))" fillOpacity={0.12} />
                  <Radar name="Proposed Full Hybrid Framework" dataKey={models[models.length - 1].name} stroke="hsl(var(--chart-1))" fill="hsl(var(--chart-1))" fillOpacity={0.25} strokeWidth={2} />
                </>
              )}
            </RadarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
