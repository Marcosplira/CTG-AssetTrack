interface FerramentaCTG {
    codigo_identificacao: string;
    nome: string;
    categoria: string;
    numero_patrimonio: string;
    localizacao: string;
    responsavel: string | null;
    situacao: 'DISPONIVEL' | 'EMPRESTADA' | 'MANUTENCAO' | 'BAIXADA';
}

interface RespostaAPI {
    empresa: string;
    total: number;
    ferramentas: FerramentaCTG[];
}

async function consultarInventarioCTG(): Promise<void> {
    try {
        const apiToken = process.env.ASSETTRACK_API_TOKEN;
        if (!apiToken) {
            throw new Error('Defina ASSETTRACK_API_TOKEN no ambiente antes de consultar a API.');
        }

        const apiUrl = process.env.ASSETTRACK_API_URL ?? 'http://127.0.0.1:8000/api/ferramentas/';
        const resposta = await fetch(apiUrl, {
            headers: { Authorization: `Bearer ${apiToken}` },
        });
        if (!resposta.ok) {
            throw new Error(`A API respondeu com HTTP ${resposta.status}`);
        }

        const dados = (await resposta.json()) as RespostaAPI;

        console.log(`=== RELATÓRIO DE ATIVOS - ${dados.empresa} ===`);
        console.log(`Total de equipamentos monitorados: ${dados.total}\n`);

        dados.ferramentas.forEach((item) => {
            console.log(
                `[${item.codigo_identificacao}] ${item.nome} | Patrimônio: ${item.numero_patrimonio} | Status: ${item.situacao}`,
            );
        });
    } catch (erro) {
        console.error('Erro ao conectar com o servidor Django:', erro);
    }
}

consultarInventarioCTG();
