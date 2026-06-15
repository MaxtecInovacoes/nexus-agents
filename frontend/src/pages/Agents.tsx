import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Bot, Trash2, Edit, MessageSquare, Plug } from 'lucide-react';
import { useAgentStore } from '@/stores/agentStore';

export default function Agents() {
  const { agents, fetchAgents, deleteAgent, loading } = useAgentStore();
  const [filter, setFilter] = useState<'all' | 'active' | 'inactive'>('all');

  useEffect(() => {
    fetchAgents();
  }, []);

  const filteredAgents = agents.filter(agent => {
    if (filter === 'all') return true;
    return agent.status === filter;
  });

  const handleDelete = async (id: string) => {
    if (confirm('Tem certeza que deseja deletar este agente?')) {
      await deleteAgent(id);
    }
  };

  const getNicheIcon = (niche: string) => {
    switch (niche) {
      case 'vendas': return '💰';
      case 'suporte': return '🎧';
      case 'atendimento': return '💬';
      default: return '🤖';
    }
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">Agentes</h1>
          <p className="text-gray-400">Gerencie seus agentes de IA</p>
        </div>
        <Link to="/agents/new" className="btn-primary flex items-center gap-2">
          <Plus className="w-5 h-5" />
          Novo Agente
        </Link>
      </div>

      {/* Filters */}
      <div className="flex gap-2 mb-6">
        {(['all', 'active', 'inactive'] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-4 py-2 rounded-lg transition-colors ${
              filter === f
                ? 'bg-primary-600 text-white'
                : 'bg-dark-200 text-gray-400 hover:bg-dark-100'
            }`}
          >
            {f === 'all' ? 'Todos' : f === 'active' ? 'Ativos' : 'Inativos'}
          </button>
        ))}
      </div>

      {/* Agents Grid */}
      {loading ? (
        <div className="text-center py-12 text-gray-400">Carregando...</div>
      ) : filteredAgents.length === 0 ? (
        <div className="text-center py-12">
          <Bot className="w-16 h-16 mx-auto text-gray-600 mb-4" />
          <p className="text-gray-400 mb-4">Nenhum agente encontrado</p>
          <Link to="/agents/new" className="btn-primary">
            Criar primeiro agente
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredAgents.map((agent) => (
            <div key={agent.id} className="card hover:border-primary-500/50 transition-colors">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 bg-primary-600/20 rounded-lg flex items-center justify-center text-2xl">
                    {getNicheIcon(agent.niche)}
                  </div>
                  <div>
                    <h3 className="font-semibold">{agent.name}</h3>
                    <p className="text-sm text-gray-400 capitalize">{agent.niche}</p>
                  </div>
                </div>
                <span className={`px-2 py-1 rounded text-xs ${
                  agent.status === 'active' ? 'bg-green-500/20 text-green-400' : 'bg-gray-500/20 text-gray-400'
                }`}>
                  {agent.status === 'active' ? 'Ativo' : 'Inativo'}
                </span>
              </div>

              {agent.description && (
                <p className="text-sm text-gray-400 mb-4 line-clamp-2">{agent.description}</p>
              )}

              <div className="flex items-center gap-4 text-sm text-gray-500 mb-4">
                <span className="flex items-center gap-1">
                  <Plug className="w-4 h-4" />
                  {agent.integrations?.length || 0} integrações
                </span>
                <span className="flex items-center gap-1">
                  <MessageSquare className="w-4 h-4" />
                  {agent.tools?.length || 0} ferramentas
                </span>
              </div>

              <div className="flex gap-2">
                <Link
                  to={`/agents/${agent.id}`}
                  className="flex-1 btn-secondary flex items-center justify-center gap-2"
                >
                  <Edit className="w-4 h-4" />
                  Editar
                </Link>
                <button
                  onClick={() => handleDelete(agent.id)}
                  className="px-3 py-2 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
