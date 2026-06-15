import { useState, useEffect, useRef } from 'react';
import { Upload, FileText, Search, Trash2, Plus, Database, GitMerge, AlertTriangle } from 'lucide-react';
import { knowledgeApi } from '@/services/api';

interface KB {
  id: string;
  name: string;
  description?: string;
  document_count: number;
  created_at: string;
}

interface Document {
  id: string;
  title: string;
  source?: string;
  chunk_count: number;
  created_at: string;
}

interface DuplicateGroup {
  original: {
    id: string;
    title: string;
    content_preview: string;
    created_at: string;
  };
  duplicates: {
    id: string;
    title: string;
    similarity: number;
    created_at: string;
  }[];
}

export default function KnowledgeBase() {
  const [kbs, setKbs] = useState<KB[]>([]);
  const [selectedKb, setSelectedKb] = useState<KB | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [showNewKb, setShowNewKb] = useState(false);
  const [newKbName, setNewKbName] = useState('');
  const [newKbDesc, setNewKbDesc] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [duplicates, setDuplicates] = useState<DuplicateGroup[]>([]);
  const [showDuplicates, setShowDuplicates] = useState(false);
  const [loadingDuplicates, setLoadingDuplicates] = useState(false);

  useEffect(() => {
    fetchKnowledgeBases();
  }, []);

  useEffect(() => {
    if (selectedKb) {
      fetchDocuments(selectedKb.id);
    }
  }, [selectedKb]);

  const fetchKnowledgeBases = async () => {
    try {
      const data = await knowledgeApi.list();
      setKbs(data);
      if (data.length > 0 && !selectedKb) {
        setSelectedKb(data[0]);
      }
    } catch (error) {
      console.error('Error fetching KBs:', error);
    }
  };

  const fetchDocuments = async (kbId: string) => {
    try {
      const data = await knowledgeApi.getDocuments(kbId);
      setDocuments(data);
    } catch (error) {
      console.error('Error fetching documents:', error);
    }
  };

  const handleCreateKb = async () => {
    if (!newKbName.trim()) return;
    try {
      const kb = await knowledgeApi.create({ name: newKbName, description: newKbDesc });
      setKbs([kb, ...kbs]);
      setSelectedKb(kb);
      setShowNewKb(false);
      setNewKbName('');
      setNewKbDesc('');
    } catch (error) {
      console.error('Error creating KB:', error);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedKb) return;

    setUploading(true);
    try {
      await knowledgeApi.upload(selectedKb.id, file);
      fetchDocuments(selectedKb.id);
      alert('Documento enviado com sucesso! Processamento em andamento...');
    } catch (error) {
      console.error('Error uploading:', error);
      alert('Erro ao enviar documento');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim() || !selectedKb) return;
    try {
      const results = await knowledgeApi.search(selectedKb.id, searchQuery);
      setSearchResults(results);
    } catch (error) {
      console.error('Error searching:', error);
    }
  };

  const handleDeleteDocument = async (docId: string) => {
    if (!selectedKb) return;
    if (!confirm('Tem certeza que deseja deletar este documento?')) return;
    try {
      await knowledgeApi.deleteDocument(selectedKb.id, docId);
      fetchDocuments(selectedKb.id);
    } catch (error) {
      console.error('Error deleting:', error);
    }
  };

  const handleFindDuplicates = async () => {
    if (!selectedKb) return;
    setLoadingDuplicates(true);
    setShowDuplicates(true);
    try {
      const result = await knowledgeApi.findDuplicates(selectedKb.id);
      setDuplicates(result.duplicates || []);
    } catch (error) {
      console.error('Error finding duplicates:', error);
      setDuplicates([]);
    } finally {
      setLoadingDuplicates(false);
    }
  };

  const handleRemoveDuplicates = async () => {
    if (!selectedKb) return;
    if (!confirm(`Remover ${duplicates.reduce((acc, g) => acc + g.duplicates.length, 0)} duplicatas?`)) return;
    try {
      const result = await knowledgeApi.removeDuplicates(selectedKb.id);
      alert(`Removidas ${result.removed} duplicatas!`);
      setShowDuplicates(false);
      setDuplicates([]);
      fetchDocuments(selectedKb.id);
    } catch (error) {
      console.error('Error removing duplicates:', error);
    }
  };

  return (
    <div className="h-full flex">
      {/* Sidebar - KBs */}
      <div className="w-64 bg-dark-300 border-r border-gray-700 flex flex-col">
        <div className="p-4 border-b border-gray-700 flex items-center justify-between">
          <h2 className="font-semibold">Bases de Conhecimento</h2>
          <button
            onClick={() => setShowNewKb(true)}
            className="p-1 rounded hover:bg-dark-200"
          >
            <Plus className="w-5 h-5" />
          </button>
        </div>

        {showNewKb && (
          <div className="p-4 border-b border-gray-700 bg-dark-200">
            <input
              type="text"
              value={newKbName}
              onChange={(e) => setNewKbName(e.target.value)}
              placeholder="Nome da KB"
              className="input mb-2"
            />
            <input
              type="text"
              value={newKbDesc}
              onChange={(e) => setNewKbDesc(e.target.value)}
              placeholder="Descrição (opcional)"
              className="input mb-2"
            />
            <div className="flex gap-2">
              <button onClick={handleCreateKb} className="btn-primary text-sm py-1">
                Criar
              </button>
              <button onClick={() => setShowNewKb(false)} className="btn-secondary text-sm py-1">
                Cancelar
              </button>
            </div>
          </div>
        )}

        <div className="flex-1 overflow-auto p-2">
          {kbs.map((kb) => (
            <button
              key={kb.id}
              onClick={() => setSelectedKb(kb)}
              className={`w-full p-3 rounded-lg text-left mb-1 transition-colors ${
                selectedKb?.id === kb.id
                  ? 'bg-primary-600/20 text-primary-400'
                  : 'hover:bg-dark-200'
              }`}
            >
              <div className="font-medium truncate">{kb.name}</div>
              <div className="text-xs text-gray-400">{kb.document_count} documentos</div>
            </button>
          ))}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {selectedKb ? (
          <>
            {/* Header */}
            <div className="p-4 border-b border-gray-700 flex items-center justify-between">
              <div>
                <h1 className="text-xl font-bold">{selectedKb.name}</h1>
                {selectedKb.description && (
                  <p className="text-sm text-gray-400">{selectedKb.description}</p>
                )}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={handleFindDuplicates}
                  className="btn-secondary flex items-center gap-2"
                  title="Detectar duplicatas"
                >
                  <GitMerge className="w-5 h-5" />
                  Duplicatas
                </button>
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleUpload}
                  accept=".txt,.md,.pdf,.csv"
                  className="hidden"
                />
                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                  className="btn-primary flex items-center gap-2"
                >
                  <Upload className="w-5 h-5" />
                  {uploading ? 'Enviando...' : 'Upload'}
                </button>
              </div>
            </div>

            {/* Duplicates Panel */}
            {showDuplicates && (
              <div className="border-b border-gray-700 bg-dark-200 p-4">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-yellow-500" />
                    <h3 className="font-semibold">Duplicatas Detectadas</h3>
                  </div>
                  <div className="flex gap-2">
                    {duplicates.length > 0 && (
                      <button
                        onClick={handleRemoveDuplicates}
                        className="btn-danger text-sm py-1"
                      >
                        Remover Todas ({duplicates.reduce((acc, g) => acc + g.duplicates.length, 0)})
                      </button>
                    )}
                    <button
                      onClick={() => setShowDuplicates(false)}
                      className="btn-secondary text-sm py-1"
                    >
                      Fechar
                    </button>
                  </div>
                </div>
                {loadingDuplicates ? (
                  <p className="text-gray-400">Procurando duplicatas...</p>
                ) : duplicates.length === 0 ? (
                  <p className="text-green-400">Nenhuma duplicata encontrada!</p>
                ) : (
                  <div className="space-y-3 max-h-60 overflow-auto">
                    {duplicates.map((group, i) => (
                      <div key={i} className="bg-dark-300 rounded p-3">
                        <div className="text-sm text-gray-400 mb-2">
                          Original: <span className="text-white">{group.original.title}</span>
                        </div>
                        {group.duplicates.map((dup, j) => (
                          <div key={j} className="flex items-center justify-between text-sm ml-4 border-l-2 border-red-500/50 pl-2">
                            <span className="text-gray-300">
                              {dup.title} ({Math.round(dup.similarity * 100)}% similar)
                            </span>
                            <button
                              onClick={() => {
                                knowledgeApi.deleteDocument(selectedKb.id, dup.id).then(() => {
                                  handleFindDuplicates();
                                  fetchDocuments(selectedKb.id);
                                });
                              }}
                              className="text-red-400 hover:text-red-300"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Search */}
            <div className="p-4 border-b border-gray-700">
              <div className="flex gap-3">
                <div className="flex-1 relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                    placeholder="Buscar na base de conhecimento..."
                    className="input pl-10"
                  />
                </div>
                <button onClick={handleSearch} className="btn-primary">
                  Buscar
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-auto p-4">
              {searchResults.length > 0 ? (
                <div className="space-y-4">
                  <h3 className="font-semibold text-primary-400">Resultados da Busca</h3>
                  {searchResults.map((result, i) => (
                    <div key={i} className="card">
                      <p className="text-sm mb-2">
                        Score: {(result.score * 100).toFixed(1)}%
                      </p>
                      <p className="text-gray-300">{result.content}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="space-y-4">
                  <h3 className="font-semibold">Documentos</h3>
                  {documents.length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <Database className="w-12 h-12 mx-auto mb-4 opacity-50" />
                      <p>Nenhum documento na base de conhecimento</p>
                      <p className="text-sm">Upload um documento para começar</p>
                    </div>
                  ) : (
                    <div className="grid gap-4">
                      {documents.map((doc) => (
                        <div key={doc.id} className="card flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <FileText className="w-8 h-8 text-primary-500" />
                            <div>
                              <div className="font-medium">{doc.title}</div>
                              <div className="text-sm text-gray-400">
                                {doc.chunk_count} chunks • {new Date(doc.created_at).toLocaleDateString()}
                              </div>
                            </div>
                          </div>
                          <button
                            onClick={() => handleDeleteDocument(doc.id)}
                            className="p-2 rounded hover:bg-red-500/20 text-red-400"
                          >
                            <Trash2 className="w-5 h-5" />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-500">
            Selecione uma base de conhecimento
          </div>
        )}
      </div>
    </div>
  );
}
