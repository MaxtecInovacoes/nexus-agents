import { useState, useEffect, useRef } from 'react';
import { useAgentStore } from '@/stores/agentStore';
import { useChatStore } from '@/stores/chatStore';
import { Send, Bot, User, MessageSquare } from 'lucide-react';

export default function Conversations() {
  const { agents, fetchAgents } = useAgentStore();
  const { conversations, messages, fetchConversations, fetchMessages, sendMessage, sending } = useChatStore();
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [inputMessage, setInputMessage] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchAgents();
  }, []);

  useEffect(() => {
    if (agents.length > 0 && !selectedAgentId) {
      setSelectedAgentId(agents[0].id);
    }
  }, [agents]);

  useEffect(() => {
    if (selectedAgentId) {
      fetchConversations(selectedAgentId);
    }
  }, [selectedAgentId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!inputMessage.trim() || !selectedAgentId) return;
    try {
      await sendMessage(selectedAgentId, inputMessage);
      setInputMessage('');
    } catch (error) {
      console.error('Error sending message:', error);
    }
  };

  return (
    <div className="h-full flex">
      {/* Agents List */}
      <div className="w-64 bg-dark-300 border-r border-gray-700 flex flex-col">
        <div className="p-4 border-b border-gray-700">
          <h2 className="font-semibold">Selecionar Agente</h2>
        </div>
        <div className="flex-1 overflow-auto p-2">
          {agents.map((agent) => (
            <button
              key={agent.id}
              onClick={() => setSelectedAgentId(agent.id)}
              className={`w-full p-3 rounded-lg text-left mb-1 transition-colors ${
                selectedAgentId === agent.id
                  ? 'bg-primary-600/20 text-primary-400'
                  : 'hover:bg-dark-200'
              }`}
            >
              <div className="font-medium truncate">{agent.name}</div>
              <div className="text-xs text-gray-400 capitalize">{agent.niche}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col">
        {selectedAgentId ? (
          <>
            {/* Messages */}
            <div className="flex-1 overflow-auto p-4 space-y-4">
              {messages.length === 0 ? (
                <div className="text-center text-gray-500 mt-12">
                  <MessageSquare className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Envie uma mensagem para começar a conversa</p>
                </div>
              ) : (
                messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    {msg.role === 'assistant' && (
                      <div className="w-8 h-8 bg-primary-600 rounded-full flex items-center justify-center flex-shrink-0">
                        <Bot className="w-5 h-5" />
                      </div>
                    )}
                    <div
                      className={`max-w-[70%] rounded-lg p-3 ${
                        msg.role === 'user'
                          ? 'bg-primary-600 text-white'
                          : 'bg-dark-200'
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                      <div className={`text-xs mt-1 ${
                        msg.role === 'user' ? 'text-primary-200' : 'text-gray-500'
                      }`}>
                        {new Date(msg.created_at).toLocaleTimeString()}
                      </div>
                    </div>
                    {msg.role === 'user' && (
                      <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center flex-shrink-0">
                        <User className="w-5 h-5" />
                      </div>
                    )}
                  </div>
                ))
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="p-4 border-t border-gray-700">
              <div className="flex gap-3">
                <input
                  type="text"
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
                  placeholder="Digite sua mensagem..."
                  className="input flex-1"
                  disabled={sending}
                />
                <button
                  onClick={handleSend}
                  disabled={!inputMessage.trim() || sending}
                  className="btn-primary px-6 flex items-center gap-2"
                >
                  <Send className="w-5 h-5" />
                  {sending ? '...' : 'Enviar'}
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-500">
            Selecione um agente para conversar
          </div>
        )}
      </div>

      {/* Conversations List */}
      <div className="w-64 bg-dark-300 border-l border-gray-700 flex flex-col">
        <div className="p-4 border-b border-gray-700">
          <h2 className="font-semibold">Histórico</h2>
        </div>
        <div className="flex-1 overflow-auto p-2">
          {conversations.length === 0 ? (
            <p className="text-sm text-gray-500 p-2">Nenhuma conversa</p>
          ) : (
            conversations.map((conv) => (
              <button
                key={conv.id}
                className="w-full p-3 rounded-lg text-left mb-1 bg-dark-200 hover:bg-dark-100 transition-colors"
              >
                <div className="text-sm font-medium truncate">
                  {conv.user_id || 'Usuário Anônimo'}
                </div>
                <div className="text-xs text-gray-400">
                  {new Date(conv.started_at).toLocaleString()}
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {conv.messages_count} mensagens
                </div>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
