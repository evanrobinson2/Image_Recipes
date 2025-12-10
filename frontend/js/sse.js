// Server-Sent Events (SSE) client

function startSSEConnection(requestData, onEvent) {
    // Close any existing connection
    if (window.sseEventSource) {
        window.sseEventSource.close();
    }
    
    // Log API call
    console.log('🔵 API CALL:', {
        endpoint: '/api/create',
        method: 'POST',
        recipeItems: requestData.recipeItems?.length || 0,
        referenceImageIds: requestData.referenceImageIds?.length || 0,
        freeTextDescription: requestData.freeTextDescription || null
    });
    
    // Create new EventSource-like connection using fetch with streaming
    fetch('/api/create', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData)
    })
    .then(response => {
        console.log('🟢 API RESPONSE: Connection established', {
            status: response.status,
            statusText: response.statusText,
            headers: Object.fromEntries(response.headers.entries())
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let eventCount = 0;
        
        function readChunk() {
            reader.read().then(({ done, value }) => {
                if (done) {
                    console.log('🟢 API RESPONSE: Stream ended', { totalEvents: eventCount });
                    return;
                }
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || ''; // Keep incomplete line in buffer
                
                lines.forEach(line => {
                    if (line.startsWith('data: ')) {
                        try {
                            const data = JSON.parse(line.slice(6));
                            eventCount++;
                            console.log(`🟢 API RESPONSE: SSE Event #${eventCount}`, {
                                status: data.status,
                                message: data.message,
                                image_url: data.image_url || null,
                                is_final: data.is_final || false,
                                fullEvent: data
                            });
                            // Handle async callback - if onEvent returns a promise, handle it
                            const result = onEvent(data);
                            if (result && typeof result.then === 'function') {
                                result.catch(error => {
                                    console.error('❌ Error in async event handler:', error);
                                });
                            }
                        } catch (e) {
                            console.error('❌ Failed to parse SSE data:', e, { line });
                        }
                    }
                });
                
                readChunk();
            }).catch(error => {
                console.error('❌ SSE read error:', error);
                onEvent({ status: 'error', message: 'Connection error' });
            });
        }
        
        readChunk();
    })
    .catch(error => {
        console.error('❌ API CALL ERROR:', {
            endpoint: '/api/create',
            error: error.message,
            stack: error.stack
        });
        onEvent({ status: 'error', message: 'Failed to connect to server' });
    });
}

