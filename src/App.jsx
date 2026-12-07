/* eslint-disable react-hooks/refs -- createElement receives refs and event handlers without reading them during render. */
import { createElement as h, useState, useRef, useEffect } from 'react';
    const suggestions = [
      { icon: 'document', text: 'Documents needed to import goods into Morocco' },
      { icon: 'container', text: 'Who pays demurrage if a container is delayed?' },
      { icon: 'truck', text: 'Conditions to become a road carrier' },
      { icon: 'hazard', text: 'Rules for transporting dangerous goods' }
    ];
    const sources = {
      import: { title: 'Import documentation guide', reference: 'Sample article · Page 12', jurisdiction: 'MA', snippet: 'Import declarations are generally accompanied by commercial and transport documentation. Requirements depend on the goods and applicable procedures.' },
      customs: { title: 'Customs procedures overview', reference: 'Sample article · Page 8', jurisdiction: 'MA', snippet: 'The documents required for clearance can vary according to the nature and origin of the goods.' },
      maritime: { title: 'Maritime transport terms', reference: 'Sample clause · Page 24', jurisdiction: 'INT', snippet: 'Responsibility for charges associated with delayed container return depends on the relevant agreement and circumstances.' },
      road: { title: 'Road transport requirements', reference: 'Sample article · Page 5', jurisdiction: 'MA', snippet: 'Operating as a road carrier may be subject to authorization and professional requirements.' },
      dangerous: { title: 'Dangerous goods transport guide', reference: 'Sample section · Page 17', jurisdiction: 'INT', snippet: 'The classification, packaging, marking and documentation of dangerous goods depend on the applicable transport rules.' }
    };
    function Icon({ name, size = 20, className = '' }) {
      const common = { width: size, height: size, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.6, strokeLinecap: 'round', strokeLinejoin: 'round', className, 'aria-hidden': true };
      const shapes = {
        truck: [h('path', { key: 1, d: 'M3 5h12v11H3zM15 9h3l3 3v4h-6z' }), h('circle', { key: 2, cx: 7, cy: 17, r: 2 }), h('circle', { key: 3, cx: 18, cy: 17, r: 2 })],
        document: [h('path', { key: 1, d: 'M6 3h8l4 4v14H6zM14 3v5h5M9 12h6M9 16h6' })],
        container: [h('path', { key: 1, d: 'M3 7h18v11H3zM7 7v11M11 7v11M15 7v11M19 7v11M5 21h14' })],
        hazard: [h('path', { key: 1, d: 'M12 3 3 20h18L12 3zM12 9v4M12 17h.01' })],
        arrow: [h('path', { key: 1, d: 'M5 12h14M14 7l5 5-5 5' })],
        send: [h('path', { key: 1, d: 'M12 19V5M6 11l6-6 6 6' })],
        close: [h('path', { key: 1, d: 'M6 6l12 12M18 6 6 18' })],
        external: [h('path', { key: 1, d: 'M13 5h6v6M19 5l-8 8M19 14v5H5V5h5' })],
        spark: [h('path', { key: 1, d: 'm12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3zM19 16l.7 2.3L22 19l-2.3.7L19 22l-.7-2.3L16 19l2.3-.7L19 16z' })]
      };
      return h('svg', common, shapes[name]);
    }
    function makeAnswer(question) {
      const q = question.toLowerCase();
      if (q.includes('import') || q.includes('document')) return { text: 'For an import into Morocco, you’ll typically need a commercial invoice, a packing list, a transport document and a customs declaration. Depending on the goods, certificates or permits may also be required.\n\nCheck the requirements for your specific product before shipping.', citations: ['import', 'customs'] };
      if (q.includes('demurrage') || q.includes('container') || q.includes('delay')) return { text: 'Who pays demurrage depends on the contract, the shipping terms and the reason for the delay. Start by checking the carrier’s terms and the agreement between the parties.', citations: ['maritime'] };
      if (q.includes('road') || q.includes('carrier')) return { text: 'Becoming a road carrier can involve authorization, professional capacity and vehicle requirements. The exact conditions depend on the type of transport and the route.', citations: ['road'] };
      if (q.includes('dangerous') || q.includes('hazard')) return { text: 'Dangerous goods must be classified and transported according to the rules for the relevant mode of transport. Packaging, labeling and accompanying documents are important considerations.', citations: ['dangerous'] };
      return { text: 'I couldn’t find an answer to that question in the sample material. Try asking about customs documents, road transport, demurrage or dangerous goods.', citations: [], notCovered: true };
    }
    function App() {
      const [messages, setMessages] = useState([]);
      const [input, setInput] = useState('');
      const [loading, setLoading] = useState(false);
      const [error, setError] = useState(false);
      const [lastQuestion, setLastQuestion] = useState('');
      const [sourceKey, setSourceKey] = useState(null);
      const listRef = useRef(null);
      const closeRef = useRef(null);
      const triggerRef = useRef(null);
      const timerRef = useRef(null);
      useEffect(() => () => clearTimeout(timerRef.current), []);
      useEffect(() => { if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight; }, [messages, loading, error]);
      useEffect(() => {
        if (!sourceKey) return;
        closeRef.current?.focus();
        const onKeyDown = (event) => {
          if (event.key === 'Escape') setSourceKey(null);
          if (event.key === 'Tab') {
            const nodes = document.querySelectorAll('[data-testid="source-sheet"] button');
            if (!nodes.length) return;
            if (event.shiftKey && document.activeElement === nodes[0]) { event.preventDefault(); nodes[nodes.length - 1].focus(); }
            else if (!event.shiftKey && document.activeElement === nodes[nodes.length - 1]) { event.preventDefault(); nodes[0].focus(); }
          }
        };
        document.addEventListener('keydown', onKeyDown);
        return () => { document.removeEventListener('keydown', onKeyDown); triggerRef.current?.focus(); };
      }, [sourceKey]);
      function reply(question, forceSuccess = false) {
        setError(false); setLoading(true); setLastQuestion(question);
        timerRef.current = setTimeout(() => {
          setLoading(false);
          if (!forceSuccess && question.trim().toLowerCase() === 'error') { setError(true); return; }
          setMessages(previous => [...previous, { role: 'assistant', ...makeAnswer(question) }]);
        }, 1100);
      }
      function submit(question) {
        const text = question.trim();
        if (!text || loading) return;
        setInput(''); setMessages(previous => [...previous, { role: 'user', text }]); reply(text);
      }
      function openSample() {
        const s = sources[sourceKey];
        const contents = ['ILLUSTRATIVE SAMPLE — NOT AN OFFICIAL DOCUMENT', '', s.title, s.reference, 'Jurisdiction: ' + s.jurisdiction, '', s.snippet].join('\n');
        const url = URL.createObjectURL(new Blob([contents], { type: 'text/plain' }));
        window.open(url, '_blank', 'noopener,noreferrer');
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      }
      const source = sourceKey && sources[sourceKey];
      return h('main', { className: 'flex min-h-[100dvh] items-center justify-center sm:p-6' },
        h('section', { className: 'relative flex h-[100dvh] w-full max-w-[430px] flex-col overflow-hidden bg-white shadow-[0_20px_70px_rgba(11,37,69,0.12)] sm:h-[min(844px,calc(100dvh-3rem))] sm:rounded-[28px]', 'aria-label': 'Logistics Assistant chat' },
          h('header', { className: 'z-10 flex shrink-0 items-center gap-3 border-b border-[#e8eef0] bg-white px-5 pb-4 pt-[max(1rem,env(safe-area-inset-top))]' },
            h('div', { className: 'flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#0B2545] text-white' }, h(Icon, { name: 'truck', size: 23 })),
            h('div', { className: 'min-w-0 flex-1' },
              h('h1', { className: 'text-[15px] font-bold tracking-[-0.02em] text-[#0B2545]' }, 'Logistics Assistant'),
              h('p', { className: 'mt-0.5 text-[12px] font-medium text-[#71818b]' }, 'Customs ', h('span', { className: 'text-[#13A89E]' }, '•'), ' Maritime ', h('span', { className: 'text-[#13A89E]' }, '•'), ' Road')
            ),
            h('div', { className: 'flex items-center gap-1.5 rounded-full bg-[#eaf8f6] px-2.5 py-1.5 text-[11px] font-semibold text-[#087b73]' }, h('span', { className: 'h-1.5 w-1.5 rounded-full bg-[#13A89E]' }), 'Demo')
          ),
          h('div', { ref: listRef, className: 'min-h-0 flex-1 overflow-y-auto px-5', role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversation' },
            messages.length === 0 ? h('div', { className: 'flex h-full flex-col' },
              h('div', { className: 'pt-10 sm:pt-12' },
                h('div', { className: 'flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e8f7f5] text-[#0c8f86]' }, h(Icon, { name: 'spark', size: 24 })),
                h('p', { className: 'mt-6 text-[11px] font-bold uppercase tracking-[0.16em] text-[#0c8f86]' }, 'Your logistics companion'),
                h('h2', { className: 'mt-2 text-[28px] font-bold leading-[1.18] tracking-[-0.04em] text-[#0B2545]' }, 'How can I help', h('br'), 'you today?'),
                h('p', { className: 'mt-3 max-w-[310px] text-[14px] leading-6 text-[#647782]' }, 'Ask a question about customs, maritime or road transport regulations.')
              ),
              h('div', { className: 'mt-8' },
                h('div', { className: 'mb-3 flex items-center gap-2' }, h('span', { className: 'text-[11px] font-bold uppercase tracking-[0.14em] text-[#819199]' }, 'Try asking'), h('div', { className: 'h-px flex-1 bg-[#e9eff0]' })),
                h('div', { className: 'flex flex-col gap-2' }, suggestions.map(item => h('button', { key: item.text, type: 'button', 'data-testid': 'suggestion-chip', onClick: () => submit(item.text), className: 'group flex min-h-[53px] w-full items-center gap-3 rounded-2xl border border-[#e3ebed] bg-white px-3.5 py-2.5 text-left transition hover:border-[#13A89E] hover:bg-[#f6fbfa] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#13A89E]' },
                  h('span', { className: 'flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#f0f6f6] text-[#168e87]' }, h(Icon, { name: item.icon, size: 17 })),
                  h('span', { className: 'flex-1 text-[13px] font-medium leading-[1.4] text-[#284251]' }, item.text),
                  h(Icon, { name: 'arrow', size: 16, className: 'shrink-0 text-[#9aabad] group-hover:text-[#13A89E]' })
                )))
              ),
              h('p', { className: 'mb-4 mt-auto pt-5 text-center text-[11px] leading-4 text-[#829299]' }, 'Sample answers and sources for demonstration only.')
            ) : h('div', { className: 'flex flex-col gap-5 py-6' },
              h('div', { className: 'flex justify-center' }, h('span', { className: 'rounded-full bg-[#f1f5f5] px-3 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-[#7e9096]' }, 'Conversation')),
              messages.map((message, index) => message.role === 'user'
                ? h('div', { key: index, className: 'flex justify-end' }, h('div', { 'data-testid': 'message-user', className: 'max-w-[85%] rounded-2xl rounded-br-md bg-[#0B2545] px-4 py-3 text-[14px] leading-6 text-white' }, message.text))
                : h('div', { key: index, className: 'flex items-start gap-2.5' },
                  h('div', { className: 'flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#e8f7f5] text-[#0c8f86]' }, h(Icon, { name: 'spark', size: 17 })),
                  h('div', { className: 'min-w-0 max-w-[85%]' },
                    h('p', { className: 'mb-1.5 pl-1 text-[11px] font-semibold text-[#71838b]' }, 'Logistics Assistant'),
                    h('div', { 'data-testid': 'message-assistant', className: 'rounded-2xl rounded-tl-md bg-[#f1f5f5] px-4 py-3 text-[14px] leading-6 text-[#29434f]' },
                      h('p', { className: 'whitespace-pre-line' }, message.text),
                      message.notCovered && h('p', { className: 'mt-3 rounded-xl bg-[#fff5df] px-3 py-2 text-[12px] font-medium leading-5 text-[#805914]' }, 'Not found in the indexed documents.'),
                      message.citations.length > 0 && h('div', { className: 'mt-3 flex flex-wrap items-center gap-1.5 border-t border-[#dfe8e8] pt-3' },
                        h('span', { className: 'mr-1 text-[11px] font-semibold text-[#738891]' }, 'Sources'),
                        message.citations.map((key, i) => h('button', { key, type: 'button', 'data-testid': 'citation-chip', onClick: event => { triggerRef.current = event.currentTarget; setSourceKey(key); }, className: 'rounded-full border border-[#b7dcd8] bg-white px-2.5 py-0.5 text-[11px] font-bold text-[#087b73] hover:bg-[#e8f7f5] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#13A89E]', 'aria-label': 'Open source ' + (i + 1) }, '[' + (i + 1) + ']'))
                      )
                    )
                  )
                )
              ),
              loading && h('div', { className: 'flex items-start gap-2.5', 'aria-label': 'Assistant is typing' }, h('div', { className: 'flex h-8 w-8 items-center justify-center rounded-xl bg-[#e8f7f5] text-[#0c8f86]' }, h(Icon, { name: 'spark', size: 17 })), h('div', { className: 'flex h-10 items-center gap-1.5 rounded-2xl rounded-tl-md bg-[#f1f5f5] px-4' }, [0, 1, 2].map(i => h('span', { key: i, className: 'h-1.5 w-1.5 animate-pulse rounded-full bg-[#72918d]', style: { animationDelay: i * 150 + 'ms' } })))),
              error && h('div', { 'data-testid': 'error-banner', role: 'alert', className: 'flex items-center justify-between gap-3 rounded-2xl border border-[#f3d5d3] bg-[#fff3f2] px-4 py-3 text-[13px] text-[#a43d39]' }, h('span', null, 'Something went wrong. Please try again.'), h('button', { type: 'button', onClick: () => reply(lastQuestion, true), className: 'shrink-0 font-bold underline underline-offset-2' }, 'Retry'))
            )
          ),
          h('div', { className: 'shrink-0 border-t border-[#edf1f2] bg-white px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3' },
            h('form', { className: 'flex items-center gap-2 rounded-2xl border border-[#dae5e6] bg-[#f9fbfb] p-1.5 pl-4 focus-within:border-[#13A89E]', onSubmit: event => { event.preventDefault(); submit(input); } },
              h('label', { htmlFor: 'chat-input', className: 'sr-only' }, 'Ask a logistics question'),
              h('input', { id: 'chat-input', 'data-testid': 'chat-input', value: input, onChange: event => setInput(event.target.value), onKeyDown: event => { if (event.key === 'Enter' && (event.nativeEvent.isComposing || event.keyCode === 229)) event.preventDefault(); }, placeholder: 'Ask a logistics question...', autoComplete: 'off', className: 'min-w-0 flex-1 bg-transparent py-2 text-[14px] text-[#0B2545] outline-none placeholder:text-[#97a7ad]' }),
              h('button', { type: 'submit', 'data-testid': 'send-button', disabled: !input.trim() || loading, 'aria-label': 'Send message', className: 'flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#13A89E] text-white transition hover:bg-[#087b73] disabled:cursor-not-allowed disabled:bg-[#cddbdc] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B2545]' }, h(Icon, { name: 'send', size: 19 }))
            ),
            h('p', { className: 'pt-2.5 text-center text-[11px] leading-4 text-[#8a999e]' }, 'Informational only, not legal advice.')
          ),
          source && h('div', { className: 'absolute inset-0 z-20 flex items-end justify-center bg-[#0B2545]/45', onMouseDown: event => { if (event.target === event.currentTarget) setSourceKey(null); } },
            h('section', { 'data-testid': 'source-sheet', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'source-title', className: 'w-full rounded-t-[26px] bg-white px-5 pb-[max(1.5rem,env(safe-area-inset-bottom))] pt-3 shadow-2xl' },
              h('div', { className: 'mx-auto h-1 w-10 rounded-full bg-[#d6e1e2]' }),
              h('div', { className: 'mt-5 flex items-center justify-between' }, h('div', null, h('p', { className: 'text-[11px] font-bold uppercase tracking-[0.14em] text-[#0c8f86]' }, 'Reference'), h('h2', { id: 'source-title', className: 'mt-1 text-xl font-bold tracking-[-0.03em]' }, 'Source')), h('button', { ref: closeRef, type: 'button', onClick: () => setSourceKey(null), 'aria-label': 'Close source', className: 'flex h-9 w-9 items-center justify-center rounded-full bg-[#f1f5f5] text-[#526b75] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#13A89E]' }, h(Icon, { name: 'close', size: 18 }))),
              h('div', { className: 'mt-5 rounded-2xl border border-[#e3ebed] p-4' },
                h('div', { className: 'flex items-start gap-3' }, h('div', { className: 'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#e8f7f5] text-[#0c8f86]' }, h(Icon, { name: 'document', size: 20 })), h('div', { className: 'min-w-0 flex-1' }, h('h3', { className: 'text-[15px] font-bold leading-5' }, source.title), h('p', { className: 'mt-1 text-[12px] text-[#74878e]' }, source.reference)), h('span', { className: 'rounded-full bg-[#eaf8f6] px-2 py-1 text-[10px] font-bold text-[#087b73]' }, source.jurisdiction)),
                h('blockquote', { className: 'mt-4 rounded-xl bg-[#f5f8f8] px-4 py-3 text-[13px] leading-6 text-[#526b75]' }, '“' + source.snippet + '”'),
                h('p', { className: 'mt-3 text-[11px] leading-4 text-[#829299]' }, 'Illustrative sample, not an official source.')
              ),
              h('button', { type: 'button', onClick: openSample, className: 'mt-4 flex w-full items-center justify-center gap-2 rounded-2xl bg-[#0B2545] px-4 py-3.5 text-[14px] font-bold text-white hover:bg-[#173f62] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#13A89E]' }, 'Open document', h(Icon, { name: 'external', size: 16 }))
            )
          )
        )
      );
    }
    export default App;
