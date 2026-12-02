import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ExportarPage from "@/app/(app)/exportar/page";
import { resposta } from "@/test/fetch";

// Responde cada endpoint pela URL (as duas consultas da tela saem em paralelo).
function mockApi(itensPrevisao: unknown[] = [{ item_id: 1 }]) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.includes("/dashboard/resumo")) return resposta(200, { possui_dados: true });
      if (url.includes("/previsoes/resumo")) return resposta(200, { itens: itensPrevisao });
      return resposta(404, { detail: "não mapeado no teste" });
    }),
  );
}

beforeEach(() => mockApi());

describe("Exportar relatório: parâmetros", () => {
  it("o relatório de previsões explica que usa a previsão mensal dos próximos 3 meses", async () => {
    render(<ExportarPage />);

    expect(
      await screen.findByText(
        "Este relatório não tem filtro de período. Ele usa as previsões mensais dos próximos 3 meses geradas no último treinamento.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/diári/i)).not.toBeInTheDocument();
  });

  it("o relatório de consumo troca o texto pelo filtro de período", async () => {
    render(<ExportarPage />);

    fireEvent.click(await screen.findByRole("button", { name: /Consumo consolidado do período/ }));

    expect(screen.getByLabelText("Período")).toBeInTheDocument();
    expect(screen.queryByText(/não tem filtro de período/)).not.toBeInTheDocument();
  });

  it("avisa quando ainda não há previsões geradas", async () => {
    mockApi([]);
    render(<ExportarPage />);

    expect(await screen.findByText(/Ainda não há previsões geradas/)).toBeInTheDocument();
  });
});
