'use client';

import React, { useState, useEffect } from 'react';
import { Database, Search, Download, Filter } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { getLexicalEntries } from '@/services/api';
import type { LexicalEntry } from '@/lib/types';

function countAttestedStages(e: LexicalEntry): number {
  return (
    2 +
    (e.prakritSource === 'Rule-Derived' ? 0 : 1) +
    (e.apabhramshaSource === 'Rule-Derived' ? 0 : 1) +
    (e.oldMarathiSource === 'Rule-Derived' ? 0 : 1)
  );
}

export default function LexicalDatasetPage() {
  const [entries, setEntries] = useState<LexicalEntry[]>([]);
  const [filtered, setFiltered] = useState<LexicalEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [validationFilter, setValidationFilter] = useState('all');
  const [page, setPage] = useState(1);
  const pageSize = 50;

  useEffect(() => {
    getLexicalEntries().then((data) => {
      setEntries(data);
      setFiltered(data);
      setLoading(false);
    });
  }, []);

  useEffect(() => {
    let result = entries;
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (e) =>
          e.sanskrit.includes(search) ||
          e.modernMarathi.includes(search) ||
          e.meaning.toLowerCase().includes(q) ||
          e.id.toLowerCase().includes(q)
      );
    }
    if (sourceFilter !== 'all') {
      result = result.filter((e) => e.stratum === sourceFilter);
    }
    if (validationFilter !== 'all') {
      if (validationFilter === 'has-rule') {
        result = result.filter((e) => countAttestedStages(e) < 5);
      } else {
        const target = Number(validationFilter);
        result = result.filter((e) => countAttestedStages(e) === target);
      }
    }
    setFiltered(result);
    setPage(1);
  }, [search, sourceFilter, validationFilter, entries]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const paged = filtered.slice((page - 1) * pageSize, page * pageSize);

  const handleExport = () => {
    const headers = ['ID', 'Sanskrit', 'Prakrit', 'Apabhramsha', 'Old Marathi', 'Modern Marathi', 'IPA', 'Meaning', 'Source', 'Validation'];
    const rows = filtered.map((e) =>
      [e.id, e.sanskrit, e.prakrit, e.apabhramsha, e.oldMarathi, e.modernMarathi, e.ipa, e.meaning, e.source, e.validation]
        .map((v) => `"${v}"`)
        .join(',')
    );
    const csv = [headers.join(','), ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'sanskrit_marathi_cognate_dataset.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) {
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
          <Database className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Diachronic Lexical Dataset</h1>
        </div>
        <p className="text-sm text-muted-foreground">
          Explore aligned Sanskrit–Prakrit–Apabhramsha–Marathi cognate pairs with philological provenance.
        </p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-5">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="flex items-center gap-2 rounded-lg border border-border px-3">
              <Search className="h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search entries..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="border-0 focus-visible:ring-0 px-0"
              />
            </div>
            <Select value={sourceFilter} onValueChange={setSourceFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filter by source" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Strata</SelectItem>
                <SelectItem value="Tadbhava (regular change)">Tadbhava (regular)</SelectItem>
                <SelectItem value="Tadbhava (complex clusters)">Tadbhava (clusters)</SelectItem>
                <SelectItem value="Tatsama (adapted)">Tatsama (adapted)</SelectItem>
                <SelectItem value="Deshya / substrate">Deshya / substrate</SelectItem>
              </SelectContent>
            </Select>
            <Select value={validationFilter} onValueChange={setValidationFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filter by stage coverage" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Stage Coverage</SelectItem>
                <SelectItem value="5">5/5 Attested (Full)</SelectItem>
                <SelectItem value="4">4/5 Attested</SelectItem>
                <SelectItem value="3">3/5 Attested</SelectItem>
                <SelectItem value="2">2/5 Attested (Pair Only)</SelectItem>
                <SelectItem value="has-rule">Has Rule-Derived Stages</SelectItem>
              </SelectContent>
            </Select>
            <Button onClick={handleExport} variant="outline" className="gap-2">
              <Download className="h-4 w-4" />
              Export CSV
            </Button>
          </div>
          {filtered.length > pageSize && (
            <div className="flex items-center justify-between pt-4 px-1 border-t border-border mt-2">
              <span className="text-xs text-muted-foreground">
                Showing {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, filtered.length)} of {filtered.length}
              </span>
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}>
                  Previous
                </Button>
                <span className="text-xs text-muted-foreground">Page {page} / {totalPages}</span>
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page === totalPages}>
                  Next
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Table */}
      <Card>
        <CardContent className="pt-2">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3 px-1">
            <span className="text-sm text-muted-foreground">
              {filtered.length} of {entries.length} entries
            </span>
            <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
              <span className="inline-flex items-center gap-1">
                <span className="inline-block h-2 w-2 rounded-full bg-emerald-500" />
                Attested (Dictionary)
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="inline-flex items-center justify-center rounded border border-amber-500/60 px-1 text-[9px] font-medium text-amber-600 dark:text-amber-400">R</span>
                Rule-Derived (FST R1–R5)
              </span>
              <span className="provenance-badge">CDIAL &amp; Wiktionary</span>
            </div>
          </div>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Sanskrit</TableHead>
                  <TableHead>Prakrit</TableHead>
                  <TableHead>Apabhramsha</TableHead>
                  <TableHead>Old Marathi</TableHead>
                  <TableHead>Modern Marathi</TableHead>
                  <TableHead>IPA</TableHead>
                  <TableHead>Meaning</TableHead>
                  <TableHead>Validation</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filtered.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={9} className="text-center py-8 text-muted-foreground">
                      <Filter className="h-6 w-6 mx-auto mb-2 opacity-40" />
                      No entries match the current filters.
                    </TableCell>
                  </TableRow>
                ) : (
                  paged.map((entry) => {
                    const attestedCount = countAttestedStages(entry);
                    const renderStage = (word: string, src?: string | null) => {
                      const isRule = src === 'Rule-Derived';
                      return (
                        <div className="inline-flex items-center gap-1">
                          <span>{word}</span>
                          {isRule ? (
                            <span
                              title="Rule-Derived via FST (R1–R5)"
                              className="inline-flex items-center justify-center rounded border border-amber-500/60 px-1 text-[9px] font-medium text-amber-600 dark:text-amber-400"
                            >
                              R
                            </span>
                          ) : (
                            <span
                              title="Attested in dictionary"
                              className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-500"
                            />
                          )}
                        </div>
                      );
                    };
                    return (
                    <TableRow key={entry.id} className="hover:bg-muted/50">
                      <TableCell className="mono text-xs">{entry.id}</TableCell>
                      <TableCell className="devanagari font-medium">{entry.sanskrit}</TableCell>
                      <TableCell className="devanagari text-muted-foreground">{renderStage(entry.prakrit, entry.prakritSource)}</TableCell>
                      <TableCell className="devanagari text-muted-foreground">{renderStage(entry.apabhramsha, entry.apabhramshaSource)}</TableCell>
                      <TableCell className="devanagari text-muted-foreground">{renderStage(entry.oldMarathi, entry.oldMarathiSource)}</TableCell>
                      <TableCell className="devanagari font-medium">{entry.modernMarathi}</TableCell>
                      <TableCell className="mono text-xs text-muted-foreground">{entry.ipa}</TableCell>
                      <TableCell className="text-xs">{entry.meaning}</TableCell>
                      <TableCell>
                        <Badge
                          variant={attestedCount === 5 ? 'default' : 'outline'}
                          className="text-[10px] whitespace-nowrap"
                          title={`${attestedCount} of 5 stages attested in dictionaries; remaining stages are FST Rule-Derived`}
                        >
                          {attestedCount === 5 ? 'Attested (5/5)' : `${attestedCount}/5 Attested`}
                        </Badge>
                      </TableCell>
                    </TableRow>
                    );
                  })
                )}
              </TableBody>
            </Table>
          </div>
          {filtered.length > pageSize && (
            <div className="flex items-center justify-between pt-4 px-1 border-t border-border mt-2">
              <span className="text-xs text-muted-foreground">
                Showing {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, filtered.length)} of {filtered.length}
              </span>
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}>
                  Previous
                </Button>
                <span className="text-xs text-muted-foreground">Page {page} / {totalPages}</span>
                <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page === totalPages}>
                  Next
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
