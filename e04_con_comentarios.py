"""
VLSI Studio - Generador, Compilador y Simulador de Sumadores en Verilog
Autor: [Tu Nombre]
Fecha: 2024
Descripción: App completa para generar, compilar y simular sumadores
"""

# ============================================
# IMPORTACIÓN DE LIBRERÍAS
# ============================================
import tkinter as tk  # GUI principal
from tkinter import ttk, scrolledtext, messagebox, filedialog  # Widgets tkinter
import subprocess  # Para ejecutar comandos externos (iverilog, vsim, etc)
import threading  # Para hilos (no bloquear GUI)
import re  # Expresiones regulares para resaltado
import os  # Manejo de archivos y rutas
import datetime  # Timestamps para logs

class VLSIStudio:
    """
    Clase principal de la aplicación
    """
    
    # ============================================
    # CONSTANTES DE CLASE
    # ============================================
    ARQUITECTURAS = ["ripple_carry", "carry_lookahead", "carry_select", "carry_save"]  # Tipos de sumadores
    TIMESCALES    = ["1ns/1ps", "1ns/100ps", "10ns/1ns"]  # Escalas de tiempo Verilog
    KEYWORDS      = (r'\b(module|endmodule|input|output|wire|reg|assign|'  # Palabras clave Verilog
                    r'parameter|always|begin|end|if|else|for|initial|'      # para resaltado
                    r'posedge|negedge|integer|localparam|generate|genvar)\b')
    
    def __init__(self, root):
        """Constructor: inicializa la ventana principal"""
        self.root = root
        self.root.title("VLSI Studio - Generador de Sumadores")
        self.root.geometry("1200x700")
        self.dir_trabajo = tk.StringVar(value=os.getcwd())  # Directorio actual
        
        self._construir_ui()  # Construye toda la interfaz
    
    def _construir_ui(self):
        """Construye la interfaz gráfica completa"""
        # ============================================
        # ENCABEZADO SUPERIOR
        # ============================================
        header = tk.Frame(self.root, bg="#313138", pady=8)
        header.pack(fill="x")
        tk.Label(header, text="VLSI Studio",
                 font=("Arial", 14, "bold"), bg="#313138", 
                 fg="#388EAF").pack(side="left", padx=15)
        tk.Label(header, text="Generador - Compilador - Simulador de Sumadores en Verilog",
                 font=("Arial", 9), bg="#313138", 
                 fg="#207759").pack(side="left")
         
        # ============================================
        # PANEL IZQUIERDO (PARÁMETROS)
        # ============================================
        izq = tk.Frame(self.root, bg="#313138", width=250)
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        self._construir_panel_izq(izq)

        # ============================================
        # PANEL DERECHO (EDITORES + CONSOLA)
        # ============================================
        der = tk.Frame(self.root)
        der.pack(side="left", fill="both", expand=True)
        self._construir_panel_der(der)

        # ============================================
        # BARRA DE ESTADO INFERIOR
        # ============================================
        self.status = tk.StringVar(value="Listo. Configura los parámetros y presiona Generar.")
        tk.Label(self.root, textvariable=self.status,
                 anchor="w", bg="#263238", fg="#80CBC4",
                 font=("Arial", 9), pady=3).pack(fill="x", side="bottom")

    def _construir_panel_izq(self, parent):
        """Construye el panel izquierdo con todos los controles"""
        
        # Funciones helper para crear labels con estilo
        def sec(texto):
            """Crea un label de sección (título)"""
            tk.Label(parent, text=texto,
                 font=("Arial", 9, "bold"), bg="#313138", 
                 fg="#345C7F").pack(fill="x", padx=0, pady=(10, 2))
        
        def lbl(texto):
            """Crea un label normal"""
            tk.Label(parent, text=texto,
                 font=("Arial", 8), bg="#313138", 
                 fg="#EBDBDB").pack(fill="x", padx=12, pady=(4, 0))

        # ============================================
        # SECCIÓN MÓDULO - Parámetros del sumador
        # ============================================
        sec(" MÓDULO ")
        
        lbl("Nombre: ")
        self.e_mod = self._entry_dark(parent, "adder")  # Entry con estilo oscuro

        lbl("Bits (N): ")
        self.e_n = self._entry_dark(parent, "4")

        lbl("Arquitectura: ")
        self.var_arq = tk.StringVar(value=self.ARQUITECTURAS[0])
        ttk.Combobox(parent, textvariable=self.var_arq, 
                     values=self.ARQUITECTURAS,
                     width=17, state="readonly").pack(padx=12, anchor="w")
        
        # ============================================
        # SECCIÓN TESTBENCH - Parámetros de simulación
        # ============================================
        sec(" TESTBENCH ")

        lbl("Numero de pruebas: ")
        self.e_test = self._entry_dark(parent, "20")

        lbl("Timescale: ")
        self.var_ts = tk.StringVar(value=self.TIMESCALES[0])
        ttk.Combobox(parent, textvariable=self.var_ts, values=self.TIMESCALES,
                     state="readonly", width=12).pack(padx=12, anchor="w")
        
        # ============================================
        # CHECKBOXES - Carry in y generación VCD
        # ============================================
        self.var_cin = tk.BooleanVar(value=True)  # Carry in
        self.var_vcd = tk.BooleanVar(value=True)  # Generar archivo VCD

        for var, txt in [(self.var_cin, " Carry in"),
             (self.var_vcd, " Generar VCD")]:
            tk.Checkbutton(parent, text=txt, variable=var,
                           bg="#263338", fg="#FFFFFF", 
                           selectcolor="#370012", 
                           activebackground="#263338", 
                           font=("Arial", 9)).pack(
                            anchor='w', padx=10, pady=2)
        
        # ============================================
        # MÓDULO 1: SELECTOR DE COMPILADOR (NUEVO)
        # ============================================
        sec(" COMPILADOR ")
        lbl("Selecciona el compilador:")
        self.var_compilador = tk.StringVar(value="iverilog (Icarus)")  # Variable para el combobox
        ttk.Combobox(parent,
                     textvariable=self.var_compilador,
                     values=["iverilog (Icarus)", "vsim (ModelSim)"],  # Opciones
                     state="readonly", width=20).pack(padx=12, anchor="w", pady=(0,4))
        
        # ============================================
        # SECCIÓN DIRECTORIO DE SALIDA
        # ============================================
        sec(" DIRECTORIO DE SALIDA ")
        frame_dir = tk.Frame(parent, bg="#263338")
        frame_dir.pack(fill="x", padx=12, pady=5)
        tk.Entry(frame_dir, textvariable=self.dir_trabajo, 
                 width=20, bg="#313138", fg="white", 
                 font=("courier", 8)).pack(side="left")
        tk.Button(frame_dir, text="...", command=self._sel_dir,  # Botón para seleccionar directorio
                  width=5).pack(side="left", padx=3)
        
        # ============================================
        # BOTONES DE ACCIÓN PRINCIPALES
        # ============================================
        sec(" ACCIONES ")
        acciones = [
            ("  Generar código",    "#43CE43", self._generar),      # Verde
            ("  Guardar archivos", "#4345B9", self._guardar_archivos), # Azul
            ("  Compilar", "#8F4147", self._compilar),              # Rojo
            ("  Simular", "#9D32B5", self._simular),                # Púrpura
            ("  Todo en uno", "#B4B117", self._todo_en_uno)         # Amarillo
        ]
        for txt, color, cmd in acciones:
            tk.Button(parent, text=txt, command=cmd,
                      bg=color, fg="white", font=("Arial", 9),
                      pady=5, activebackground=color).pack(
                          fill="x", padx=12, pady=2)
    
    def _construir_panel_der(self, parent):
        """Construye el panel derecho con las pestañas"""
        self.nb = ttk.Notebook(parent)  # Notebook para pestañas
        self.nb.pack(fill="both", expand=True, pady=5)

        self.txt = {}  # Diccionario para guardar los widgets de texto
        
        # ============================================
        # MÓDULO 3: NUEVAS PESTAÑAS (5 en total)
        # ============================================
        pestanias = [
            ("modulo1", "Sumador 1"),      # Pestaña 1: Ripple Carry
            ("tb1", "Testbench 1"),         # Pestaña 2: Testbench Ripple
            ("modulo2", "Sumador 2"),       # Pestaña 3: Carry Lookahead
            ("tb2", "Testbench 2"),         # Pestaña 4: Testbench CLA
            ("consola", "Consola")          # Pestaña 5: Consola de salida
        ]
        
        # Crear cada pestaña con su ScrolledText
        for key, label in pestanias:
            frame = tk.Frame(self.nb, bg="#1E1E1E")
            self.nb.add(frame, text=label)
            t = scrolledtext.ScrolledText(
                frame, font=('consolas', 10),
                bg="#1E1E1E", fg="white",
                insertbackground="white",
                wrap=tk.NONE)  # Sin wrap para código
            t.pack(fill="both", expand=True)
            self.txt[key] = t  # Guardar referencia
        
        # ============================================
        # CONFIGURAR TAGS PARA EDITORES DE CÓDIGO
        # ============================================
        for key in ("modulo1", "tb1", "modulo2", "tb2"):
            self._setup_tags(self.txt[key])  # Tags para resaltado de sintaxis
        
        # ============================================
        # MÓDULO 2.3: TAGS DE COLOR PARA CONSOLA (NUEVO)
        # ============================================
        self.txt["consola"].tag_configure("error", foreground="#FF5252")    # Rojo para errores
        self.txt["consola"].tag_configure("ok", foreground="#69F0AE")      # Verde para éxito
        self.txt["consola"].tag_configure("info", foreground="#40C4FF")    # Azul para info
        self.txt["consola"].tag_configure("warning", foreground="#FFD740") # Amarillo para warnings

    # ============================================
    # FUNCIONES DE GENERACIÓN DE CÓDIGO VERILOG
    # ============================================

    def _gen_modulo_ripple_carry(self, nombre, n, cin, ts):
        """Genera código Verilog para sumador Ripple Carry"""
        cin_port = ",\n    input          cin" if cin else ""  # Puerto cin opcional
        cin_expr = " + cin" if cin else ""  # Expresión cin opcional
        fecha    = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Timestamp
        
        # Template del módulo Ripple Carry
        return (
            f"`timescale {ts}\n"
            f"// {'='*54}\n"
            f"// Módulo  : {nombre}_ripple\n"
            f"// Tipo    : Ripple Carry Adder\n"
            f"// Desc.   : Sumador combinacional parametrizable {n} bits\n"
            f"// Generado: {fecha}\n"
            f"// {'='*54}\n\n"
            f"module {nombre}_ripple #(\n"
            f"    parameter N = {n}\n"
            f")(\n"
            f"    input  [N-1:0] a,\n"
            f"    input  [N-1:0] b{cin_port},\n"
            f"    output [N-1:0] sum,\n"
            f"    output         cout\n"
            f");\n"
            f"    assign {{cout, sum}} = a + b{cin_expr};\n\n"  # Suma directa
            f"endmodule\n"
        )

    def _gen_modulo_carry_lookahead(self, nombre, n, cin, ts):
        """
        MÓDULO 3: Genera código Verilog para sumador Carry Lookahead (CLA)
        """
        cin_port = ",\n    input          cin" if cin else ""
        fecha    = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # ============================================
        # GENERAR ECUACIONES DE CARRY PARA CADA BIT
        # ============================================
        carry_logic = []
        for i in range(n):
            if i == 0:
                # C1 = G0 | (P0 & cin)
                carry_logic.append(f"    wire C{i+1} = G[{i}] | (P[{i}] & cin);")
            else:
                # C[i+1] = G[i] | (P[i] & C[i])
                carry_logic.append(f"    wire C{i+1} = G[{i}] | (P[{i}] & C{i});")
        
        carry_logic_str = "\n".join(carry_logic)
        
        # Template del módulo Carry Lookahead
        return (
            f"`timescale {ts}\n"
            f"// {'='*54}\n"
            f"// Módulo  : {nombre}_cla\n"
            f"// Tipo    : Carry Lookahead Adder\n"
            f"// Desc.   : Sumador CLA parametrizable de {n} bits\n"
            f"// Generado: {fecha}\n"
            f"// {'='*54}\n\n"
            f"module {nombre}_cla #(\n"
            f"    parameter N = {n}\n"
            f")(\n"
            f"    input  [N-1:0] a,\n"
            f"    input  [N-1:0] b{cin_port},\n"
            f"    output [N-1:0] sum,\n"
            f"    output         cout\n"
            f");\n\n"
            f"    // Señales internas\n"
            f"    wire [N-1:0] G, P;  // Generate y Propagate\n"
            f"    wire [N:0]   C;     // Carries internos\n\n"
            f"    // Generate (G) y Propagate (P) por cada bit\n"
            f"    assign G = a & b;           // G[i] = a[i] & b[i]\n"
            f"    assign P = a ^ b;           // P[i] = a[i] ^ b[i]\n\n"
            f"    // Carry inicial\n"
            f"    assign C[0] = cin;\n\n"
            f"    // Generación de carries (ecuaciones de lookahead)\n"
            f"{carry_logic_str}\n\n"
            f"    // Suma final\n"
            f"    assign sum = P ^ C[N-1:0];  // S[i] = P[i] ^ C[i]\n"
            f"    assign cout = G[N-1] | (P[N-1] & C[N-1]);\n\n"
            f"endmodule\n"
        )

    def _gen_testbench(self, nombre, n, cin, vcd, ts, num_t, tipo="ripple"):
        """
        MÓDULO 3: Genera testbench parametrizable para cualquier tipo de sumador
        """
        sufijo = "_ripple" if tipo == "ripple" else "_cla"
        nombre_mod = f"{nombre}{sufijo}"
        
        # Elementos condicionales según opciones
        cin_d   = "\n    reg          cin;" if cin else ""  # Declaración de cin
        cin_c   = f"\n        .cin  (cin)," if cin else ""  # Conexión de cin
        cin_r   = "\n            cin = $random % 2;" if cin else ""  # Estímulo aleatorio para cin
        cin_sum = " + cin" if cin else ""  # Expresión de suma con cin
        vcd_blk = (f'\n        $dumpfile("tb_{nombre_mod}.vcd");\n'
                   f'        $dumpvars(0, tb_{nombre_mod});') if vcd else ""  # Bloque VCD
        fecha   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Template del testbench
        return (
            f"`timescale {ts}\n"
            f"// {'='*54}\n"
            f"// Testbench: tb_{nombre_mod}\n"
            f"// DUT      : {nombre_mod} ({n} bits, {tipo} adder)\n"
            f"// Generado : {fecha}\n"
            f"// {'='*54}\n\n"
            f"module tb_{nombre_mod};\n"
            f"    parameter N         = {n};\n"
            f"    parameter NUM_TESTS = {num_t};\n\n"
            f"    reg  [N-1:0] a, b;{cin_d}\n"
            f"    wire [N-1:0] sum;\n"
            f"    wire         cout;\n"
            f"    integer i, errors, passed;\n"
            f"    reg [N:0] expected;\n\n"
            f"    {nombre_mod} #(.N(N)) dut (\n"
            f"        .a    (a),\n"
            f"        .b    (b),{cin_c}\n"
            f"        .sum  (sum),\n"
            f"        .cout (cout)\n"
            f"    );\n\n"
            f"    initial begin{vcd_blk}\n"
            f"        errors = 0; passed = 0;\n"
            f'        $display("\\n=== {nombre_mod} | N=%0d | Tests=%0d ===\\n", N, NUM_TESTS);\n\n'
            f"        for (i = 0; i < NUM_TESTS; i = i + 1) begin\n"
            f"            a = $random % (1 << N);\n"  # Valor aleatorio para a
            f"            b = $random % (1 << N);{cin_r}\n"  # Valor aleatorio para b
            f"            #10;\n"  # Esperar 10 unidades de tiempo
            f"            expected = a + b{cin_sum};\n"  # Resultado esperado
            f"            if ({{cout, sum}} !== expected) begin\n"
            f'                $display("  FAIL [%0d] a=%0d b=%0d esperado=%0d obtenido=%0d", \n'
            f'                         i, a, b, expected, {{cout, sum}});\n'
            f"                errors = errors + 1;\n"
            f"            end else passed = passed + 1;\n"
            f"        end\n\n"
            f"        if (errors == 0)\n"
            f'            $display("  PASS: %0d/%0d tests correctos.\\n", passed, NUM_TESTS);\n'
            f"        else\n"
            f'            $display("  FAIL: %0d errores de %0d tests.\\n", errors, NUM_TESTS);\n\n'
            f"        $finish;\n"  # Terminar simulación
            f"    end\n\n"
            f"endmodule\n"
        )
    
    # ============================================
    # ACCIONES PRINCIPALES DE LA APLICACIÓN
    # ============================================
    
    def _generar(self):
        """
        MÓDULO 3: Genera código para ambos tipos de sumadores
        """
        nombre, n, num_t = self._get_params()  # Obtener parámetros
        if nombre is None:  # Si hay error en parámetros
            return
        cin = self.var_cin.get()
        vcd = self.var_vcd.get()
        ts  = self.var_ts.get()

        # ============================================
        # GENERAR CÓDIGO PARA AMBOS SUMADORES
        # ============================================
        mod1 = self._gen_modulo_ripple_carry(nombre, n, cin, ts)  # Ripple Carry
        tb1  = self._gen_testbench(nombre, n, cin, vcd, ts, num_t, "ripple")
        
        mod2 = self._gen_modulo_carry_lookahead(nombre, n, cin, ts)  # Carry Lookahead
        tb2  = self._gen_testbench(nombre, n, cin, vcd, ts, num_t, "cla")

        # ============================================
        # MOSTRAR EN LAS PESTAÑAS
        # ============================================
        codigos = [
            ("modulo1", mod1),  # Pestaña Sumador 1
            ("tb1", tb1),        # Pestaña Testbench 1
            ("modulo2", mod2),   # Pestaña Sumador 2
            ("tb2", tb2)         # Pestaña Testbench 2
        ]
        
        for key, codigo in codigos:
            self.txt[key].delete("1.0", tk.END)  # Limpiar contenido anterior
            self.txt[key].insert("1.0", codigo)  # Insertar nuevo código
            self._highlight(self.txt[key], f"{nombre}_{'ripple' if 'modulo1' in key or 'tb1' in key else 'cla'}")
        
        # ============================================
        # LOG Y FEEDBACK
        # ============================================
        self._log(f"[{datetime.datetime.now():%H:%M:%S}] Código generado para ambos sumadores: "
                  f"{nombre}_ripple y {nombre}_cla ({n} bits, cin = {'si' if cin else 'no'})", "info")
        self._set_status(f"Código generado para sumadores de {n} bits")
        self.nb.select(0)  # Cambiar a primera pestaña
    
    def _guardar_archivos(self):
        """
        MÓDULO 3: Guarda los cuatro archivos generados
        """
        nombre, n, _ = self._get_params()
        if nombre is None:
            return
        
        # ============================================
        # VERIFICAR QUE HAY CÓDIGO GENERADO
        # ============================================
        contenido_mod1 = self.txt["modulo1"].get("1.0", tk.END).strip()
        if not contenido_mod1:
            messagebox.showerror("Aviso", "Primero genera el código (Generar código)")
            return
        
        d = self.dir_trabajo.get()
        os.makedirs(d, exist_ok=True)  # Crear directorio si no existe
        
        # ============================================
        # GUARDAR LOS 4 ARCHIVOS
        # ============================================
        archivos = {
            os.path.join(d, f"{nombre}_ripple.v"): self.txt["modulo1"].get("1.0", tk.END),
            os.path.join(d, f"tb_{nombre}_ripple.v"): self.txt["tb1"].get("1.0", tk.END),
            os.path.join(d, f"{nombre}_cla.v"): self.txt["modulo2"].get("1.0", tk.END),
            os.path.join(d, f"tb_{nombre}_cla.v"): self.txt["tb2"].get("1.0", tk.END),
        }
        
        archivos_guardados = []
        for path, contenido in archivos.items():
            try:
                with open(path, 'w', encoding="utf-8") as f:
                    f.write(contenido)
                archivos_guardados.append(os.path.basename(path))
                self._log(f"    Guardado: {os.path.basename(path)}", "ok")
            except Exception as e:
                self._log(f"    Error guardando {os.path.basename(path)}: {str(e)}", "error")
        
        self._set_status(f"Archivos guardados en {d}")
        self.nb.select(4)  # Cambiar a pestaña Consola
    
    def _compilar(self):
        """
        MÓDULO 1: Compila usando iverilog o vsim según selección
        """
        nombre, n, _ = self._get_params()
        if nombre is None:
            return

        d = self.dir_trabajo.get()
        
        # ============================================
        # VERIFICAR QUE EXISTEN LOS ARCHIVOS
        # ============================================
        archivos_necesarios = [
            os.path.join(d, f"{nombre}_ripple.v"),
            os.path.join(d, f"tb_{nombre}_ripple.v"),
            os.path.join(d, f"{nombre}_cla.v"),
            os.path.join(d, f"tb_{nombre}_cla.v")
        ]
        
        archivos_faltantes = [f for f in archivos_necesarios if not os.path.exists(f)]
        if archivos_faltantes:
            mensaje = "Archivos .v no encontrados:\n"
            mensaje += "\n".join([f"  - {os.path.basename(f)}" for f in archivos_faltantes])
            mensaje += "\n\nPrimero ejecuta 'Guardar archivos'."
            messagebox.showerror("Error", mensaje)
            return

        compilador = self.var_compilador.get()
        self._log(f"\n[{datetime.datetime.now():%H:%M:%S}] Iniciando compilación con {compilador}...", "info")

        # ============================================
        # COMPILACIÓN CON ICARUS VERILOG
        # ============================================
        if "iverilog" in compilador:
            for tipo in ["ripple", "cla"]:
                out = os.path.join(d, f"sim_{nombre}_{tipo}")  # Ejecutable de salida
                mod = os.path.join(d, f"{nombre}_{tipo}.v")
                tb = os.path.join(d, f"tb_{nombre}_{tipo}.v")
                
                cmd = ["iverilog", "-o", out, tb, mod]  # Comando iverilog
                self._log(f"$ {' '.join(cmd)}", "info")
                
                # Lanzar en hilo separado
                threading.Thread(
                    target=self._ejecutar_cmd,
                    args=(cmd, d, f"sim_{nombre}_{tipo}"),
                    daemon=True
                ).start()
        
        # ============================================
        # COMPILACIÓN CON MODELSIM (vsim)
        # ============================================
        else:  # vsim
            try:
                # Paso 1: Crear librería work
                cmd_vlib = ["vlib", os.path.join(d, "work")]
                self._log(f"$ {' '.join(cmd_vlib)}", "info")
                resultado = subprocess.run(cmd_vlib, capture_output=True, text=True, cwd=d)
                
                if resultado.returncode != 0:
                    self._log(f"Error creando librería work: {resultado.stderr}", "error")
                    return
                
                # Paso 2: Compilar módulos
                for tipo in ["ripple", "cla"]:
                    mod = os.path.join(d, f"{nombre}_{tipo}.v")
                    tb = os.path.join(d, f"tb_{nombre}_{tipo}.v")
                    
                    cmd_vlog = ["vlog", mod, tb]  # Comando vlog
                    self._log(f"$ {' '.join(cmd_vlog)}", "info")
                    
                    threading.Thread(
                        target=self._ejecutar_cmd,
                        args=(cmd_vlog, d, None),
                        daemon=True
                    ).start()
                    
            except FileNotFoundError:
                self._log("  'vsim' no encontrado en PATH. Instala ModelSim.", "error")
                self._set_status("Error: vsim no encontrado")
                return

        self.nb.select(4)  # Mostrar consola

    def _simular(self):
        """
        MÓDULO 2: Ejecuta la simulación y opcionalmente abre GTKWave
        """
        nombre, n, _ = self._get_params()
        if nombre is None:
            return

        d = self.dir_trabajo.get()
        compilador = self.var_compilador.get()
        
        self._log(f"\n[{datetime.datetime.now():%H:%M:%S}] Iniciando simulación...", "info")
        
        # ============================================
        # SIMULACIÓN CON vvp (para Icarus)
        # ============================================
        if "iverilog" in compilador:
            for tipo in ["ripple", "cla"]:
                ejecutable = os.path.join(d, f"sim_{nombre}_{tipo}")
                
                if not os.path.exists(ejecutable):
                    self._log(f"  Ejecutable {ejecutable} no encontrado. ¿Compilaste primero?", "error")
                    continue
                
                cmd = ["vvp", ejecutable]  # Comando vvp
                self._log(f"$ {' '.join(cmd)}", "info")
                
                threading.Thread(
                    target=self._ejecutar_simulacion,
                    args=(cmd, d, nombre, tipo),
                    daemon=True
                ).start()
        
        # ============================================
        # SIMULACIÓN CON vsim (para ModelSim)
        # ============================================
        else:  # vsim
            for tipo in ["ripple", "cla"]:
                cmd = ["vsim", "-c", f"work.tb_{nombre}_{tipo}", "-do", "run -all; quit"]  # vsim modo consola
                self._log(f"$ {' '.join(cmd)}", "info")
                
                threading.Thread(
                    target=self._ejecutar_simulacion,
                    args=(cmd, d, nombre, tipo),
                    daemon=True
                ).start()

        self.nb.select(4)  # Mostrar consola

    def _ejecutar_simulacion(self, cmd, cwd, nombre, tipo):
        """
        MÓDULO 2.1 y 2.2: Ejecuta simulación y abre GTKWave
        """
        try:
            # Ejecutar comando con timeout de 60 segundos
            resultado = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=60
            )
            
            salida = resultado.stdout + resultado.stderr
            if salida.strip():
                # ============================================
                # COLOREAR SEGÚN RESULTADO
                # ============================================
                if "PASS" in salida or "All tests passed" in salida:
                    self._log(salida, "ok")      # Verde para éxito
                elif "FAIL" in salida or "error" in salida.lower():
                    self._log(salida, "error")    # Rojo para error
                else:
                    self._log(salida, "info")     # Azul para info

            if resultado.returncode == 0:
                self._log(f"  Simulación de {tipo} completada exitosamente", "ok")
                self._set_status(f"Simulación {tipo} completada")
                
                # ============================================
                # MÓDULO 2.2: ABRIR GTKWave
                # ============================================
                if self.var_vcd.get():
                    self._abrir_gtkwave(nombre, cwd, tipo)
            else:
                self._log(f"  Error en simulación {tipo} (código {resultado.returncode})", "error")
                self._set_status(f"Error en simulación {tipo}")

        except FileNotFoundError:
            cmd_name = cmd[0]
            self._log(
                f"   '{cmd_name}' no encontrado en PATH.\n"
                f"     Para Icarus: https://steveicarus.github.io/iverilog/\n"
                f"     Para ModelSim: Instala ModelSim desde Intel FPGA website",
                "error"
            )
            self._set_status(f"{cmd_name} no instalado")

        except subprocess.TimeoutExpired:
            self._log("   Timeout: la simulación superó 60 segundos.", "error")
            self._set_status("Timeout en simulación")

    def _abrir_gtkwave(self, nombre, directorio, tipo):
        """
        MÓDULO 2.2: Abre GTKWave de forma no bloqueante
        """
        vcd_path = os.path.join(directorio, f"tb_{nombre}_{tipo}.vcd")
        
        if not os.path.exists(vcd_path):
            self._log(f"  Archivo VCD no encontrado: {vcd_path}", "warning")
            return
        
        try:
            # Popen (NO run) para no bloquear la GUI
            subprocess.Popen(["gtkwave", vcd_path])
            self._log(f"  GTKWave abierto para {tipo}", "ok")
        except FileNotFoundError:
            self._log(
                "  GTKWave no encontrado en PATH.\n"
                "  Instalación:\n"
                "    - Linux: sudo apt install gtkwave\n"
                "    - Windows: https://gtkwave.sourceforge.net/\n"
                "    - macOS: brew install gtkwave",
                "warning"
            )
        except Exception as e:
            self._log(f"  Error abriendo GTKWave: {str(e)}", "error")

    def _todo_en_uno(self):
        """
        Ejecuta todo el flujo con delays entre pasos
        """
        self._generar()
        self.root.after(200, self._guardar_archivos)  # Delay 200ms
        self.root.after(400, self._compilar)          # Delay 400ms
        self.root.after(1800, self._simular)          # Delay 1800ms

    # ============================================
    # FUNCIONES HELPER Y UTILIDADES
    # ============================================
    
    def _get_params(self):
        """Obtiene y valida los parámetros de entrada"""
        nombre = self.e_mod.get().strip() or "adder"
        nombre = re.sub(r'[^a-zA-Z0-9_]', '', nombre)  # Limpiar caracteres especiales
        if not nombre:
            nombre = "adder"
            
        try:
            n = int(self.e_n.get())
            assert 1 <= n <= 64
        except (ValueError, AssertionError):
            messagebox.showerror("Error", "N debe ser un entero entre 1 y 64")
            return None, None, None
            
        try:
            num_t = int(self.e_test.get())
            assert num_t > 0
        except (ValueError, AssertionError):
            num_t = 30  # Valor por defecto
            
        return nombre, n, num_t
    
    def _log(self, msg, tag=None):
        """Escribe mensaje en consola con color (thread-safe)"""
        def _write():
            self.txt["consola"].insert(tk.END, str(msg) + "\n", tag or "")
            self.txt["consola"].see(tk.END)  # Auto-scroll
            self.txt["consola"].update_idletasks()
        self.root.after(0, _write)  # Ejecutar en hilo principal

    def _entry_dark(self, parent, default):
        """Crea Entry con estilo oscuro"""
        e = tk.Entry(parent, width=18, bg="#37474F", fg="white",
                     insertbackground="white", relief="flat",
                     font=("Courier", 10))
        e.insert(0, default)
        e.pack(padx=12, pady=(0, 2), anchor="w")
        return e

    def _setup_tags(self, w):
        """Configura colores para resaltado de sintaxis"""
        w.tag_configure("keyword", foreground="#569CD6")  # Azul para keywords
        w.tag_configure("comment", foreground="#6A9955",  # Verde para comentarios
                         font=("Courier New", 10, "italic"))
        w.tag_configure("number",  foreground="#B5CEA8")   # Verde claro para números
        w.tag_configure("macro",   foreground="#C586C0")   # Púrpura para macros
        w.tag_configure("modname", foreground="#4EC9B0",   # Verde agua para nombres de módulo
                         font=("Courier New", 10, "bold"))
        w.tag_configure("string",  foreground="#CE9178")   # Naranja para strings
    
    def _highlight(self, widget, mod_name):
        """Aplica resaltado de sintaxis al código"""
        content = widget.get("1.0", tk.END)
        # Limpiar tags anteriores
        for tag in ["keyword", "comment", "number", "macro", "modname", "string"]:
            widget.tag_remove(tag, "1.0", tk.END)

        # Patrones de búsqueda
        patterns = [
            ("keyword", self.KEYWORDS),                    # Palabras clave
            ("comment", r'//[^\n]*|/\*.*?\*/'),            # Comentarios
            ("number",  r'\b\d+\'[bBhHoOdD][0-9a-fA-FxXzZ_]+|\b\d+\b'),  # Números
            ("macro",   r'`\w+'),                           # Macros
            ("modname", rf'\b({re.escape(mod_name)}|tb_{re.escape(mod_name)}|dut)\b'),  # Nombres
            ("string",  r'"[^"]*"'),                        # Strings
        ]
        
        # Aplicar tags
        for tag, pattern in patterns:
            try:
                for m in re.finditer(pattern, content, re.DOTALL):
                    s = f"1.0 + {m.start()} chars"
                    e = f"1.0 + {m.end()} chars"
                    widget.tag_add(tag, s, e)
            except re.error:
                continue

    def _sel_dir(self):
        """Abre diálogo para seleccionar directorio"""
        d = filedialog.askdirectory(title="Directorio de trabajo")
        if d:
            self.dir_trabajo.set(d)
    
    def _set_status(self, msg):
        """Actualiza barra de estado (thread-safe)"""
        self.root.after(0, lambda: self.status.set(msg))

    def _ejecutar_cmd(self, cmd, cwd, ejecutable_generado):
        """
        Ejecuta comando externo en hilo separado
        """
        try:
            resultado = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=30
            )
            
            salida = resultado.stdout + resultado.stderr

            if salida.strip():
                # Colorear según resultado
                if "error" in salida.lower() or "failed" in salida.lower():
                    self._log(salida, "error")
                elif resultado.returncode == 0:
                    self._log(salida, "ok")
                else:
                    self._log(salida)

            if resultado.returncode == 0:
                if ejecutable_generado:
                    msg_ok = f"  Ejecutable generado: {ejecutable_generado}"
                    self._log(msg_ok, "ok")
                self._set_status(f"{cmd[0]} exitoso")
            else:
                self._log(f"   Error (código {resultado.returncode})", "error")
                self._set_status(f"Error en {cmd[0]}")

        except FileNotFoundError:
            self._log(
                f"   '{cmd[0]}' no encontrado en PATH.\n"
                f"     Para Icarus: https://steveicarus.github.io/iverilog/\n"
                f"     Para ModelSim: Instala ModelSim",
                "error"
            )
            self._set_status(f"{cmd[0]} no instalado")

        except subprocess.TimeoutExpired:
            self._log("   Timeout: proceso superó 30 segundos.", "error")
            self._set_status("Timeout")


# ============================================
# PUNTO DE ENTRADA PRINCIPAL
# ============================================
if __name__ == "__main__":
    root = tk.Tk()  # Crear ventana principal
    app = VLSIStudio(root)  # Crear aplicación
    root.mainloop()  # Bucle principal de eventos