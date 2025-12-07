import os
import time
import random
import logging
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import schedule

# Cria diretórios
os.makedirs('logs', exist_ok=True)
os.makedirs('config', exist_ok=True)
os.makedirs('chrome_profiles', exist_ok=True)

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/rewards_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class ContaMicrosoftRewards:
    """Gerencia uma conta individual com Chrome próprio"""
    
    def __init__(self, email, senha, nome, porta_debug):
        self.email = email
        self.senha = senha
        self.nome = nome
        self.porta_debug = porta_debug
        self.driver = None
        self.profile_dir = f'chrome_profiles/{email.replace("@", "_").replace(".", "_")}'
        os.makedirs(self.profile_dir, exist_ok=True)
    
    def iniciar_chrome(self):
        """Inicia Chrome com perfil persistente e porta de debug única"""
        if self.driver is not None:
            logging.info(f"[{self.nome}] Chrome já está aberto")
            return
        
        logging.info(f"[{self.nome}] 🌐 Iniciando Chrome na porta {self.porta_debug}...")
        
        options = webdriver.ChromeOptions()
        options.add_argument(f'--remote-debugging-port={self.porta_debug}')
        
        # Usa perfil em local com permissões corretas
        profile_path = os.path.abspath(self.profile_dir)
        options.add_argument(f'--user-data-dir={profile_path}')
        
        # Configurações para evitar problemas
        options.add_argument('--no-first-run')
        options.add_argument('--no-default-browser-check')
        options.add_argument('--disable-extensions')
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_experimental_option("detach", True)  # Mantém aberto
        
        # Tenta criar o driver
        try:
            self.driver = webdriver.Chrome(options=options)
            self.wait = WebDriverWait(self.driver, 15)
            logging.info(f"[{self.nome}] ✅ Chrome iniciado (porta {self.porta_debug})")
        except Exception as e:
            logging.error(f"[{self.nome}] ❌ Erro ao iniciar Chrome: {e}")
            logging.info(f"[{self.nome}] Tentando sem perfil persistente...")
            
            # Tenta sem perfil persistente como fallback
            options = webdriver.ChromeOptions()
            options.add_argument(f'--remote-debugging-port={self.porta_debug}')
            options.add_argument('--start-maximized')
            options.add_experimental_option("detach", True)
            
            self.driver = webdriver.Chrome(options=options)
            self.wait = WebDriverWait(self.driver, 15)
            logging.info(f"[{self.nome}] ✅ Chrome iniciado SEM perfil persistente (você precisará fazer login toda vez)")
    
    def verificar_logado(self):
        """Verifica se já está logado"""
        try:
            self.driver.get('https://rewards.microsoft.com/')
            time.sleep(4)
            
            # Verifica se está na página de rewards
            if "rewards.microsoft.com" in self.driver.current_url and "Entrar" not in self.driver.page_source:
                logging.info(f"[{self.nome}] ✅ Já está logado!")
                return True
            return False
        except:
            return False
    
    def fazer_login(self):
        """Faz login (ou pula se já estiver logado)"""
        logging.info(f"[{self.nome}] 🔐 Verificando login...")
        
        # Primeiro verifica se já está logado
        if self.verificar_logado():
            return True
        
        logging.info(f"[{self.nome}] Não está logado. Iniciando processo de login...")
        
        try:
            self.driver.get('https://login.live.com/')
            time.sleep(3)
            
            # Email
            try:
                email_field = self.wait.until(
                    EC.presence_of_element_located((By.NAME, "loginfmt"))
                )
                email_field.send_keys(self.email)
                email_field.send_keys(Keys.RETURN)
                time.sleep(3)
            except:
                if self.verificar_logado():
                    return True
            
            # Senha
            try:
                senha_field = self.wait.until(
                    EC.presence_of_element_located((By.NAME, "passwd"))
                )
                senha_field.send_keys(self.senha)
                senha_field.send_keys(Keys.RETURN)
                time.sleep(4)
            except:
                pass
            
            # Verifica 2FA
            try:
                self.driver.find_element(By.NAME, "otc")
                logging.info(f"[{self.nome}] 🔐 2FA DETECTADO!")
                logging.info(f"[{self.nome}] ⚠️  Complete o 2FA na janela do Chrome")
                
                # Aguarda login (máx 5 minutos)
                timeout = time.time() + 300
                while time.time() < timeout:
                    if "login.live.com" not in self.driver.current_url:
                        break
                    time.sleep(2)
                
                logging.info(f"[{self.nome}] ✅ 2FA completado")
                
            except NoSuchElementException:
                pass
            
            # Manter conectado
            try:
                btn_sim = self.wait.until(
                    EC.element_to_be_clickable((By.ID, "idSIButton9"))
                )
                btn_sim.click()
                time.sleep(2)
            except:
                pass
            
            if self.verificar_logado():
                logging.info(f"[{self.nome}] ✅ Login bem-sucedido!")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"[{self.nome}] ❌ Erro no login: {e}")
            return False
    
    def realizar_buscas_rewards(self):
        """Realiza 3 buscas rápidas no campo da página de Rewards"""
        logging.info(f"[{self.nome}] 🔍 Fazendo 3 buscas rápidas na página Rewards...")
        
        try:
            termos = ["notícias brasil", "clima hoje", "receitas", "tecnologia", "esportes", "filmes", "música", "jogos", "carros", "animais"]
            
            for i in range(3):
                try:
                    # Vai para página de rewards
                    self.driver.get('https://rewards.microsoft.com/')
                    time.sleep(6)
                    
                    # Encontra o campo usando o xpath correto e CLICA nele
                    search_box = self.wait.until(
                        EC.element_to_be_clickable((By.XPATH, "/html/body/div[1]/div[2]/main/div/ui-view/mee-rewards-dashboard/main/div/mee-rewards-suggested-searches/div/div/div/input"))
                    )
                    
                    # CLICA no campo
                    search_box.click()
                    time.sleep(3)
                    
                    # Gera termo de pesquisa
                    termo = f"{random.choice(termos)} {random.randint(100, 999)}"
                    
                    # DIGITA o texto
                    search_box.send_keys(termo)
                    time.sleep(3)
                    
                    logging.info(f"[{self.nome}] Digitado: {termo}")
                    
                    # Salva a aba original
                    aba_rewards = self.driver.current_window_handle
                    abas_antes = len(self.driver.window_handles)
                    
                    # DÁ ENTER
                    search_box.send_keys(Keys.ENTER)
                    logging.info(f"[{self.nome}] ENTER pressionado")
                    time.sleep(6)
                    
                    # Se abriu nova aba, fecha
                    if len(self.driver.window_handles) > abas_antes:
                        for handle in self.driver.window_handles:
                            if handle != aba_rewards:
                                self.driver.switch_to.window(handle)
                                time.sleep(1)
                                self.driver.close()
                                self.driver.switch_to.window(aba_rewards)
                                break
                    
                    logging.info(f"[{self.nome}] ✅ Pesquisa {i+1}/3 concluída")
                    time.sleep(2)
                    
                except Exception as e:
                    logging.error(f"[{self.nome}] ❌ Erro na pesquisa {i+1}: {e}")
                    continue
            
            logging.info(f"[{self.nome}] ✅ 3 pesquisas rápidas concluídas")
            
        except Exception as e:
            logging.error(f"[{self.nome}] ❌ Erro nas pesquisas rápidas: {e}")
    def realizar_buscas_bing(self, num_buscas, mobile=False):
        """Realiza buscas no Bing (para pontos desktop e mobile)"""
        tipo = "📱 Mobile" if mobile else "💻 Desktop"
        logging.info(f"[{self.nome}] {tipo} - Iniciando {num_buscas} buscas...")
        
        if mobile:
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1'
            })
        
        termos = [
            "notícias brasil", "clima hoje", "receitas fáceis", "tecnologia 2024",
            "esportes futebol", "filmes cinema", "música popular", "jogos novos",
            "viagens turismo", "saúde bem-estar", "educação online", "ciência pesquisa",
            "história mundial", "arte cultura", "moda tendências", "carros elétricos",
            "animais pets", "livros best seller", "fitness exercícios", "futebol brasileiro"
        ]
        
        sucesso = 0
        for i in range(num_buscas):
            try:
                # Vai para Bing
                self.driver.get('https://www.bing.com/')
                time.sleep(2)
                
                # Localiza campo de pesquisa
                try:
                    search_box = self.wait.until(
                        EC.presence_of_element_located((By.ID, "sb_form_q"))
                    )
                except:
                    search_box = self.wait.until(
                        EC.presence_of_element_located((By.NAME, "q"))
                    )
                
                # Limpa e digita
                search_box.clear()
                termo = f"{random.choice(termos)} {random.randint(1, 9999)}"
                search_box.send_keys(termo)
                search_box.send_keys(Keys.RETURN)
                
                time.sleep(random.uniform(4, 7))
                sucesso += 1
                
                if (i + 1) % 5 == 0:
                    logging.info(f"[{self.nome}] {tipo} - {i+1}/{num_buscas}")
                    
            except Exception as e:
                logging.warning(f"[{self.nome}] Erro na busca {i+1}: {e}")
                continue
        
        logging.info(f"[{self.nome}] {tipo} - ✅ {sucesso}/{num_buscas}")
        
        if mobile:
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
    
    def atividade_ja_completa(self, elemento):
        """Verifica se atividade já foi completada (tem check verde)"""
        try:
            # Pega o elemento pai para ter contexto maior
            parent = elemento.find_element(By.XPATH, '..')
            parent_html = parent.get_attribute('outerHTML')
            
            # Verifica se TEM o ícone de check verde (completo)
            # Quando completo: class="mee-icon mee-icon-SkypeCircleCheck"
            # Quando incompleto: class="mee-icon mee-icon-AddMedium" (ou não tem SkypeCircleCheck)
            
            if 'mee-icon-SkypeCircleCheck' in parent_html:
                logging.info(f"[{self.nome}] ✓ Atividade JÁ COMPLETA (tem check verde)")
                return True
            
            # Verifica se tem o ícone de "+"  (incompleto)
            if 'mee-icon-AddMedium' in parent_html:
                logging.info(f"[{self.nome}] ⊕ Atividade PENDENTE (tem +)")
                return False
            
            # Verifica no próprio elemento
            elemento_html = elemento.get_attribute('outerHTML')
            
            if 'mee-icon-SkypeCircleCheck' in elemento_html:
                logging.info(f"[{self.nome}] ✓ Atividade JÁ COMPLETA")
                return True
            
            if 'mee-icon-AddMedium' in elemento_html:
                logging.info(f"[{self.nome}] ⊕ Atividade PENDENTE")
                return False
            
            # Tenta encontrar o ícone nos filhos
            try:
                # Procura pelo ícone verde
                elemento.find_element(By.CSS_SELECTOR, ".mee-icon-SkypeCircleCheck")
                logging.info(f"[{self.nome}] ✓ Atividade JÁ COMPLETA (encontrou ícone)")
                return True
            except:
                pass
            
            try:
                # Procura pelo ícone de +
                elemento.find_element(By.CSS_SELECTOR, ".mee-icon-AddMedium")
                logging.info(f"[{self.nome}] ⊕ Atividade PENDENTE (encontrou +)")
                return False
            except:
                pass
            
            # Se não encontrou nenhum ícone, assume que está pendente
            logging.info(f"[{self.nome}] ? Status desconhecido, assumindo PENDENTE")
            return False
            
        except Exception as e:
            logging.warning(f"[{self.nome}] Erro ao verificar status: {e}")
            return False
    def completar_conjunto_diario(self):
        """Completa as atividades do conjunto diário"""
        try:
            logging.info(f"[{self.nome}] 📋 Completando atividades do conjunto diário...")
            self.driver.get('https://rewards.microsoft.com/')
            time.sleep(6)
            
            # Salva a aba principal do rewards
            aba_rewards = self.driver.current_window_handle
            
            atividades_completadas = 0
            max_tentativas = 20
            
            for tentativa in range(max_tentativas):
                try:
                    # Recarrega a página
                    if tentativa > 0:
                        self.driver.get('https://rewards.microsoft.com/')
                        time.sleep(5)
                    
                    # Procura TODOS os elementos com mee-icon (tanto completos quanto pendentes)
                    todos_cards = self.driver.find_elements(By.CSS_SELECTOR, "[class*='mee-icon']")
                    
                    logging.info(f"[{self.nome}] Encontrados {len(todos_cards)} cards no total")
                    
                    # Separa pendentes de completos
                    cards_pendentes = []
                    cards_completos = []
                    
                    for card in todos_cards:
                        try:
                            # Pega o HTML do card
                            card_html = card.get_attribute('outerHTML')
                            
                            # Verifica se é COMPLETO (tem check verde)
                            if 'mee-icon-SkypeCircleCheck' in card_html:
                                cards_completos.append(card)
                                continue
                            
                            # Verifica se é PENDENTE (tem +)
                            if 'mee-icon-AddMedium' in card_html:
                                # Verifica se o card tem link clicável
                                try:
                                    link = card.find_element(By.XPATH, './ancestor::a')
                                    cards_pendentes.append(link)
                                except:
                                    pass
                        except:
                            continue
                    
                    logging.info(f"[{self.nome}] ✓ Completas: {len(cards_completos)} | ⊕ Pendentes: {len(cards_pendentes)}")
                    
                    # Se não tem pendentes, termina
                    if not cards_pendentes:
                        logging.info(f"[{self.nome}] ✅ Todas as atividades foram completadas!")
                        break
                    
                    # Pega a primeira atividade pendente
                    atividade = cards_pendentes[0]
                    
                    try:
                        # Pega informações da atividade
                        texto = atividade.text[:60] if atividade.text else "Sem texto"
                        href = atividade.get_attribute('href')
                        
                        logging.info(f"[{self.nome}] 🎯 Tentando: {texto}")
                        logging.info(f"[{self.nome}] Link: {href[:80] if href else 'Sem link'}...")
                        
                        # Conta janelas antes
                        janelas_antes = len(self.driver.window_handles)
                        
                        # Clica na atividade
                        self.driver.execute_script("arguments[0].click();", atividade)
                        time.sleep(6)
                        
                        # Se abriu nova janela/aba
                        if len(self.driver.window_handles) > janelas_antes:
                            # Muda para nova janela
                            for handle in self.driver.window_handles:
                                if handle != aba_rewards:
                                    self.driver.switch_to.window(handle)
                                    break
                            
                            time.sleep(4)
                            
                            # Tenta completar a atividade
                            self.tentar_completar_atividade()
                            
                            # FECHA a aba/janela da atividade
                            self.driver.close()
                            
                            # Volta para aba rewards
                            self.driver.switch_to.window(aba_rewards)
                            atividades_completadas += 1
                            logging.info(f"[{self.nome}] ✅ Atividade completada! Total: {atividades_completadas}")
                        else:
                            # Não abriu nova janela
                            time.sleep(4)
                            self.tentar_completar_atividade()
                            
                            # Tenta voltar
                            try:
                                self.driver.back()
                                time.sleep(3)
                            except:
                                self.driver.get('https://rewards.microsoft.com/')
                                time.sleep(4)
                            
                            atividades_completadas += 1
                            logging.info(f"[{self.nome}] ✅ Atividade completada! Total: {atividades_completadas}")
                        
                        time.sleep(3)
                        
                    except Exception as e:
                        logging.warning(f"[{self.nome}] Erro ao processar atividade: {e}")
                        try:
                            self.driver.switch_to.window(aba_rewards)
                        except:
                            pass
                    
                except Exception as e:
                    logging.warning(f"[{self.nome}] Erro no loop: {e}")
                    break
            
            logging.info(f"[{self.nome}] ✅ Total de atividades completadas: {atividades_completadas}")
            
        except Exception as e:
            logging.error(f"[{self.nome}] ❌ Erro no conjunto diário: {e}")
    
    def tentar_completar_atividade(self):
        """Tenta completar uma atividade (quiz, enquete, etc)"""
        try:
            # Espera a página carregar
            time.sleep(3)
            
            # Tenta clicar em botões de quiz/enquete
            botoes = [
                (By.ID, "rqStartQuiz"),  # Botão iniciar quiz
                (By.CSS_SELECTOR, "[class*='btOption']"),  # Opções de resposta
                (By.CSS_SELECTOR, "input[type='radio']"),  # Radio buttons
                (By.CSS_SELECTOR, "input[type='checkbox']"),  # Checkboxes
                (By.CSS_SELECTOR, "[id*='btoption']"),  # Botões de opção
                (By.CSS_SELECTOR, "[class*='wk_button']"),  # Botões genéricos
            ]
            
            for by, selector in botoes:
                try:
                    elementos = self.driver.find_elements(by, selector)
                    for elemento in elementos[:5]:  # Clica nos primeiros 5
                        try:
                            if elemento.is_displayed():
                                elemento.click()
                                time.sleep(1.5)
                        except:
                            pass
                except:
                    continue
            
            # Tenta clicar no botão "próxima" ou "continuar"
            try:
                proxima = self.driver.find_element(By.ID, "NextQuestionbtn")
                for _ in range(10):  # Até 10 perguntas
                    try:
                        proxima.click()
                        time.sleep(2)
                        # Clica em uma resposta aleatória
                        opcoes = self.driver.find_elements(By.CSS_SELECTOR, "[class*='btOption']")
                        if opcoes:
                            random.choice(opcoes).click()
                            time.sleep(1)
                    except:
                        break
            except:
                pass
                
        except Exception as e:
            pass
    
    def executar_rotina(self):
        """Executa rotina completa"""
        logging.info(f"\n{'='*60}")
        logging.info(f"🚀 [{self.nome}] INICIANDO ROTINA")
        logging.info(f"{'='*60}")
        
        try:
            # 1. Faz 3 pesquisas rápidas no campo da página Rewards
            self.realizar_buscas_rewards()
            time.sleep(3)
            
            # 2. Completa conjunto diário (fecha abas automaticamente)
            self.completar_conjunto_diario()
            time.sleep(3)
            
            logging.info(f"{'='*60}")
            logging.info(f"✅ [{self.nome}] ROTINA CONCLUÍDA!")
            logging.info(f"{'='*60}\n")
            
            return True
            
        except Exception as e:
            logging.error(f"❌ [{self.nome}] Erro na rotina: {e}")
            return False


class GerenciadorContas:
    """Gerencia múltiplas contas (cada uma com Chrome próprio)"""
    
    def __init__(self):
        self.contas_obj = []
        self.carregar_contas()
    
    def carregar_contas(self):
        """Carrega contas do JSON"""
        try:
            with open('config/contas.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                contas = data.get('contas', [])
                
                porta_base = 9222
                for idx, conta in enumerate(contas):
                    if conta.get('ativa', True):
                        conta_obj = ContaMicrosoftRewards(
                            email=conta['email'],
                            senha=conta['senha'],
                            nome=conta.get('nome', f'Conta {idx+1}'),
                            porta_debug=porta_base + idx
                        )
                        self.contas_obj.append(conta_obj)
                
                logging.info(f"✅ Carregadas {len(self.contas_obj)} contas ativas")
                
        except FileNotFoundError:
            logging.error("❌ Arquivo config/contas.json não encontrado!")
        except Exception as e:
            logging.error(f"❌ Erro ao carregar contas: {e}")
    
    def configurar_todas(self):
        """Configura login inicial em todas as contas"""
        logging.info("\n" + "="*80)
        logging.info("🔧 CONFIGURAÇÃO INICIAL - LOGIN EM TODAS AS CONTAS")
        logging.info("="*80)
        logging.info(f"Total de contas: {len(self.contas_obj)}")
        logging.info("⚠️  Um Chrome será aberto para CADA conta")
        logging.info("="*80 + "\n")
        
        for conta in self.contas_obj:
            conta.iniciar_chrome()
            conta.fazer_login()
            time.sleep(3)
        
        logging.info("\n" + "="*80)
        logging.info("✅ CONFIGURAÇÃO CONCLUÍDA!")
        logging.info("="*80)
        logging.info(f"🌐 {len(self.contas_obj)} Chrome(s) aberto(s) - NÃO FECHE!")
        logging.info("⏰ Rotina executará às 09:00 e 21:00")
        logging.info("="*80 + "\n")
    
    def executar_rotina_todas(self):
        """Executa rotina em todas as contas"""
        logging.info("\n" + "="*80)
        logging.info("🤖 EXECUTANDO ROTINA DIÁRIA")
        logging.info(f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        logging.info("="*80 + "\n")
        
        resultados = []
        
        for conta in self.contas_obj:
            sucesso = conta.executar_rotina()
            resultados.append({'nome': conta.nome, 'sucesso': sucesso})
            time.sleep(5)
        
        # Relatório
        logging.info("\n" + "="*80)
        logging.info("📊 RELATÓRIO FINAL")
        logging.info("="*80)
        for r in resultados:
            status = "✅ SUCESSO" if r['sucesso'] else "❌ FALHOU"
            logging.info(f"{status} - {r['nome']}")
        logging.info("="*80 + "\n")


def main():
    """Função principal"""
    logging.info("="*80)
    logging.info("🤖 BOT MICROSOFT REWARDS - CHROME SEPARADO POR CONTA")
    logging.info("="*80 + "\n")
    
    gerenciador = GerenciadorContas()
    
    if not gerenciador.contas_obj:
        logging.error("❌ Nenhuma conta configurada!")
        return
    
    # Configuração inicial
    gerenciador.configurar_todas()
    
    # Pergunta se quer executar agora
    print("\n" + "="*80)
    executar_agora = input("Deseja executar a rotina AGORA? (s/n): ").strip().lower()
    
    if executar_agora == 's':
        gerenciador.executar_rotina_todas()
    
    # Agenda execuções
    schedule.every().day.at("09:00").do(gerenciador.executar_rotina_todas)
    schedule.every().day.at("21:00").do(gerenciador.executar_rotina_todas)
    
    logging.info("\n⏰ Agendamento ativo: 09:00 e 21:00 todos os dias")
    logging.info("🌐 Mantenha os Chrome(s) abertos!")
    logging.info("⚠️  Pressione Ctrl+C para parar\n")
    
    # Loop infinito
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        logging.info("\n👋 Bot finalizado")
        print("⚠️  Os Chrome(s) permanecerão abertos. Feche manualmente se desejar.")


if __name__ == "__main__":
    main()