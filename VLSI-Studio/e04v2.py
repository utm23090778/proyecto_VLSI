"""
VLSI Studio - Generador, Compilador y Simulador de Sumadores en Verilog
Autor: [Tu Nombre]
Fecha: 2024
Descripción: Aplicación completa para generar, compilar y simular diferentes tipos de sumadores
             (Ripple Carry y Carry Lookahead) con soporte para Icarus Verilog y ModelSim.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import subprocess
import threading
import re
import os
import datetime 

class VLSIStudio:
    """
    Aplicacion de VLSI completa:
    - Configurar parametros del sumador
    - Generar codigo Verilog parametrizable (modulo + testbench) para dos tipos de sumadores
    - Guardar archivos
    - Compilacion con iverilog o vsim (ModelSim)
    - Simulacion con vvp o vsim
    - Visualizacion de formas de onda con GTKWave
    - Mostrar resultados en consola con colores
    """

    ARQUITECTURAS = ["ripple_carry", "carry_lookahead", "carry_select", "carry_save"]
    TIMESCALES    = ["1ns/1ps", "1ns/100ps", "10ns/1ns"]
    KEYWORDS      = (r'\b(module|endmodule|input|output|wire|reg|assign|'
                    r'parameter|always|begin|end|if|else|for|initial|'
                    r'posedge|negedge|integer|localparam|generate|genvar)\b')
    
    def __init__(self, root):
        self.root = root
        self.root.title("VLSI Studio - Generador de Sumadores")
        self.root.geometry("1200x700")
        self.dir_trabajo = tk.StringVar(value=os.getcwd())
        
        self._construir_ui()
    
    def _construir_ui(self):
        #Encabezado
        header = tk.Frame(self.root, bg="#313138", pady=8)
        header.pack(fill="x")
        tk.Label(header, text="VLSI Studio",
                 font=("Arial", 14, "bold"), bg="#313138", 
                 fg="#388EAF").pack(side="left", padx=15)
        tk.Label(header, text="Generador - Compilador - Simulador de Sumadores en Verilog",
                 font=("Arial", 9), bg="#313138", 
                 fg="#207759").pack(side="left")
         
        #Panel Izquierdo (Parametros + botones)
        izq = tk.Frame(self.root, bg="#313138", width=250)
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        self._construir_panel_izq(izq)

        #Panel derecho (editor + consola)
        der = tk.Frame(self.root)
        der.pack(side="left", fill="both", expand=True)
        self._construir_panel_der(der)

        #Barra de estado
        self.status = tk.StringVar(value="Listo. Configura los parámetros y presiona Generar.")
        tk.Label(self.root, textvariable=self.status,
                 anchor="w", bg="#263238", fg="#80CBC4",
                 font=("Arial", 9), pady=3).pack(fill="x", side="bottom")

    def _construir_panel_izq(self, parent):
        def sec(texto):
            tk.Label(parent, text=texto,
                 font=("Arial", 9, "bold"), bg="#313138", 
                 fg="#345C7F").pack(fill="x", padx=0, pady=(10, 2))
        def lbl(texto):
             tk.Label(parent, text=texto,
                 font=("Arial", 8), bg="#313138", 
                 fg="#EBDBDB").pack(fill="x", padx=12, pady=(4, 0))

        #Parametros del modulo
        sec(" MÓDULO ")
        
        lbl("Nombre: ")
        self.e_mod = self._entry_dark(parent, "adder")

        lbl("Bits (N): ")
        self.e_n = self._entry_dark(parent, "4")

        lbl("Arquitectura: ")
        self.var_arq = tk.StringVar(value=self.ARQUITECTURAS[0])
        ttk.Combobox(parent, textvariable=self.var_arq, 
                     values=self.ARQUITECTURAS,
                     width=17, state="readonly").pack(padx=12, anchor="w")
        
        #Parametros del test bench
        sec(" TESTBENCH ")

        lbl("Numero de pruebas: ")
        self.e_test = self._entry_dark(parent, "20")

        lbl("Timescale: ")
        self.var_ts = tk.StringVar(value=self.TIMESCALES[0])
        ttk.Combobox(parent, textvariable=self.var_ts, values=self.TIMESCALES,
                     state="readonly", width=12).pack(padx=12, anchor="w")
        
        #Carry in y archivo vcd
        self.var_cin = tk.BooleanVar(value=True)
        self.var_vcd = tk.BooleanVar(value=True)

        for var, txt in [(self.var_cin, " Carry in"),
             (self.var_vcd, " Generar VCD")]:
            tk.Checkbutton(parent, text=txt, variable=var,
                           bg="#263338", fg="#FFFFFF", 
                           selectcolor="#370012", 
                           activebackground="#263338", 
                           font=("Arial", 9)).pack(
                            anchor='w', padx=10, pady=2)
        
        # MÓDULO 1: Selector de compilador
        sec(" COMPILADOR ")
        lbl("Selecciona el compilador:")
        self.var_compilador = tk.StringVar(value="iverilog (Icarus)")
        ttk.Combobox(parent,
                     textvariable=self.var_compilador,
                     values=["iverilog (Icarus)", "vsim (ModelSim)"],
                     state="readonly", width=20).pack(padx=12, anchor="w", pady=(0,4))
        
        #Directorio
        sec(" DIRECTORIO DE SALIDA ")
        frame_dir = tk.Frame(parent, bg="#263338")
        frame_dir.pack(fill="x", padx=12, pady=5)
        tk.Entry(frame_dir, textvariable=self.dir_trabajo, 
                 width=20, bg="#313138", fg="white", 
                 font=("courier", 8)).pack(side="left")
        tk.Button(frame_dir, text="...", command=self._sel_dir,
                  width=5).pack(side="left", padx=3)
        
        #Botones de accion
        sec(" ACCIONES ")
        acciones = [
            ("  Generar código",    "#43CE43", self._generar),
            ("  Guardar archivos", "#4345B9", self._guardar_archivos),
            ("  Compilar", "#8F4147", self._compilar),
            ("  Simular", "#9D32B5", self._simular),
            ("  Todo en uno", "#B4B117", self._todo_en_uno)
        ]
        for txt, color, cmd in acciones:
            tk.Button(parent, text=txt, command=cmd,
                      bg=color, fg="white", font=("Arial", 9),
                      pady=5, activebackground=color).pack(
                          fill="x", padx=12, pady=2)
    
    def _construir_panel_der(self, parent):
        self.nb = ttk.Notebook(parent)
        self.nb.pack(fill="both", expand=True, pady=5)

        self.txt = {}
        # MÓDULO 3: Agregamos pestañas para el segundo sumador
        pestanias = [
            ("modulo1", "Sumador 1"),
            ("tb1", "Testbench 1"),
            ("modulo2", "Sumador 2"),
            ("tb2", "Testbench 2"),
            ("consola", "Consola")
        ]
        for key, label in pestanias:
            frame = tk.Frame(self.nb, bg="#1E1E1E")
            self.nb.add(frame, text=label)
            t = scrolledtext.ScrolledText(
                frame, font=('consolas', 10),
                bg="#1E1E1E", fg="white",
                insertbackground="white",
                wrap=tk.NONE)  # Sin wrap para mejor visualización de código
            t.pack(fill="both", expand=True)
            self.txt[key] = t
        
        # Configurar tags para los editores de código
        for key in ("modulo1", "tb1", "modulo2", "tb2"):
            self._setup_tags(self.txt[key])
        
        # Configurar tags para la consola (MÓDULO 2.3)
        self.txt["consola"].tag_configure("error", foreground="#FF5252")
        self.txt["consola"].tag_configure("ok", foreground="#69F0AE")
        self.txt["consola"].tag_configure("info", foreground="#40C4FF")
        self.txt["consola"].tag_configure("warning", foreground="#FFD740")

    # Generacion de codigo en verilog

    def _gen_modulo_ripple_carry(self, nombre, n, cin, ts):
        """Genera código para sumador Ripple Carry"""
        cin_port = ",\n    input          cin" if cin else ""
        cin_expr = " + cin" if cin else ""
        fecha    = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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
            f"    assign {{cout, sum}} = a + b{cin_expr};\n\n"
            f"endmodule\n"
        )

    def _gen_modulo_carry_lookahead(self, nombre, n, cin, ts):
        """
        MÓDULO 3: Genera código para sumador Carry Lookahead (CLA)
        Implementa un CLA de N bits usando las ecuaciones de propagación (P) y generación (G)
        """
        cin_port = ",\n    input          cin" if cin else ""
        fecha    = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Generar las ecuaciones de carry para cada bit
        # Esto es más eficiente que usar un bucle generate para este caso
        carry_logic = []
        for i in range(n):
            if i == 0:
                carry_logic.append(f"    wire C{i+1} = G[{i}] | (P[{i}] & cin);")
            else:
                carry_logic.append(f"    wire C{i+1} = G[{i}] | (P[{i}] & C{i});")
        
        carry_logic_str = "\n".join(carry_logic)
        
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
        
        cin_d   = "\n    reg          cin;" if cin else ""
        cin_c   = f"\n        .cin  (cin)," if cin else ""
        cin_r   = "\n            cin = $random % 2;" if cin else ""
        cin_sum = " + cin" if cin else ""
        vcd_blk = (f'\n        $dumpfile("tb_{nombre_mod}.vcd");\n'
                   f'        $dumpvars(0, tb_{nombre_mod});') if vcd else ""
        fecha   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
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
            f"            a = $random % (1 << N);\n"
            f"            b = $random % (1 << N);{cin_r}\n"
            f"            #10;\n"
            f"            expected = a + b{cin_sum};\n"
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
            f"        $finish;\n"
            f"    end\n\n"
            f"endmodule\n"
        )
    
    # Acciones principales
    
    def _generar(self):
        """
        MÓDULO 3: Genera código para ambos tipos de sumadores
        """
        nombre, n, num_t = self._get_params()
        if nombre is None:
            return
        cin = self.var_cin.get()
        vcd = self.var_vcd.get()
        ts  = self.var_ts.get()

        # Generar código para ambos tipos de sumadores
        mod1 = self._gen_modulo_ripple_carry(nombre, n, cin, ts)
        tb1  = self._gen_testbench(nombre, n, cin, vcd, ts, num_t, "ripple")
        
        mod2 = self._gen_modulo_carry_lookahead(nombre, n, cin, ts)
        tb2  = self._gen_testbench(nombre, n, cin, vcd, ts, num_t, "cla")

        # Mostrar en las pestañas correspondientes
        codigos = [
            ("modulo1", mod1),
            ("tb1", tb1),
            ("modulo2", mod2),
            ("tb2", tb2)
        ]
        
        for key, codigo in codigos:
            self.txt[key].delete("1.0", tk.END)
            self.txt[key].insert("1.0", codigo)
            self._highlight(self.txt[key], f"{nombre}_{'ripple' if 'modulo1' in key or 'tb1' in key else 'cla'}")
        
        self._log(f"[{datetime.datetime.now():%H:%M:%S}] Código generado para ambos sumadores: "
                  f"{nombre}_ripple y {nombre}_cla ({n} bits, cin = {'si' if cin else 'no'})", "info")
        self._set_status(f"Código generado para sumadores de {n} bits")
        self.nb.select(0)
    
    def _guardar_archivos(self):
        """
        MÓDULO 3: Guarda los cuatro archivos generados
        """
        nombre, n, _ = self._get_params()
        if nombre is None:
            return
        
        # Verificar que el código existe en las pestañas
        contenido_mod1 = self.txt["modulo1"].get("1.0", tk.END).strip()
        if not contenido_mod1:
            messagebox.showerror("Aviso", "Primero genera el código (Generar código)")
            return
        
        d = self.dir_trabajo.get()
        os.makedirs(d, exist_ok=True)
        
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
        self.nb.select(4)  # Mostrar en consola
    
    def _compilar(self):
        """
        MÓDULO 1: Compila usando iverilog o vsim según la selección del usuario
        """
        nombre, n, _ = self._get_params()
        if nombre is None:
            return

        d = self.dir_trabajo.get()
        
        # Verificar archivos para ambos sumadores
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

        if "iverilog" in compilador:
            # Compilar ambos sumadores por separado
            for tipo in ["ripple", "cla"]:
                out = os.path.join(d, f"sim_{nombre}_{tipo}")
                mod = os.path.join(d, f"{nombre}_{tipo}.v")
                tb = os.path.join(d, f"tb_{nombre}_{tipo}.v")
                
                cmd = ["iverilog", "-o", out, tb, mod]
                self._log(f"$ {' '.join(cmd)}", "info")
                
                threading.Thread(
                    target=self._ejecutar_cmd,
                    args=(cmd, d, f"sim_{nombre}_{tipo}"),
                    daemon=True
                ).start()
                
        else:  # vsim (ModelSim)
            # Para ModelSim, necesitamos crear la librería work primero
            try:
                # Crear librería work
                cmd_vlib = ["vlib", os.path.join(d, "work")]
                self._log(f"$ {' '.join(cmd_vlib)}", "info")
                resultado = subprocess.run(cmd_vlib, capture_output=True, text=True, cwd=d)
                
                if resultado.returncode != 0:
                    self._log(f"Error creando librería work: {resultado.stderr}", "error")
                    return
                
                # Compilar ambos módulos
                for tipo in ["ripple", "cla"]:
                    mod = os.path.join(d, f"{nombre}_{tipo}.v")
                    tb = os.path.join(d, f"tb_{nombre}_{tipo}.v")
                    
                    cmd_vlog = ["vlog", mod, tb]
                    self._log(f"$ {' '.join(cmd_vlog)}", "info")
                    
                    threading.Thread(
                        target=self._ejecutar_cmd,
                        args=(cmd_vlog, d, None),
                        daemon=True
                    ).start()
                    
            except FileNotFoundError:
                self._log("  'vsim' no encontrado en PATH. Instala ModelSim o asegúrate de que esté en el PATH.", "error")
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
        
        # Determinar qué simulador usar según el compilador seleccionado
        if "iverilog" in compilador:
            # Simular con vvp para ambos tipos
            for tipo in ["ripple", "cla"]:
                ejecutable = os.path.join(d, f"sim_{nombre}_{tipo}")
                
                if not os.path.exists(ejecutable):
                    self._log(f"  Ejecutable {ejecutable} no encontrado. ¿Compilaste primero?", "error")
                    continue
                
                cmd = ["vvp", ejecutable]
                self._log(f"$ {' '.join(cmd)}", "info")
                
                threading.Thread(
                    target=self._ejecutar_simulacion,
                    args=(cmd, d, nombre, tipo),
                    daemon=True
                ).start()
                
        else:  # vsim
            # Simular con vsim en modo consola
            for tipo in ["ripple", "cla"]:
                cmd = ["vsim", "-c", f"work.tb_{nombre}_{tipo}", "-do", "run -all; quit"]
                self._log(f"$ {' '.join(cmd)}", "info")
                
                threading.Thread(
                    target=self._ejecutar_simulacion,
                    args=(cmd, d, nombre, tipo),
                    daemon=True
                ).start()

        self.nb.select(4)  # Mostrar consola

    def _ejecutar_simulacion(self, cmd, cwd, nombre, tipo):
        """
        MÓDULO 2.1 y 2.2: Ejecuta la simulación y luego abre GTKWave si corresponde
        """
        try:
            resultado = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=cwd,
                timeout=60  # Timeout más largo para simulación
            )
            
            salida = resultado.stdout + resultado.stderr
            if salida.strip():
                # Procesar la salida para detectar éxito/fracaso
                if "PASS" in salida or "All tests passed" in salida:
                    self._log(salida, "ok")
                elif "FAIL" in salida or "error" in salida.lower():
                    self._log(salida, "error")
                else:
                    self._log(salida, "info")

            if resultado.returncode == 0:
                self._log(f"  Simulación de {tipo} completada exitosamente", "ok")
                self._set_status(f"Simulación {tipo} completada")
                
                # MÓDULO 2.2: Abrir GTKWave si está habilitado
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
        MÓDULO 2.2: Abre GTKWave de forma no bloqueante para visualizar formas de onda
        """
        vcd_path = os.path.join(directorio, f"tb_{nombre}_{tipo}.vcd")
        
        if not os.path.exists(vcd_path):
            self._log(f"  Archivo VCD no encontrado: {vcd_path}", "warning")
            return
        
        try:
            # Popen para no bloquear la GUI
            subprocess.Popen(["gtkwave", vcd_path])
            self._log(f"  GTKWave abierto para {tipo}", "ok")
        except FileNotFoundError:
            self._log(
                "  GTKWave no encontrado en PATH.\n"
                "  Instalación:\n"
                "    - Linux (Ubuntu/Debian): sudo apt install gtkwave\n"
                "    - Windows: Descargar de https://gtkwave.sourceforge.net/\n"
                "    - macOS: brew install gtkwave",
                "warning"
            )
        except Exception as e:
            self._log(f"  Error abriendo GTKWave: {str(e)}", "error")

    def _todo_en_uno(self):
        """
        Ejecuta todo el flujo: generar, guardar, compilar y simular
        """
        self._generar()
        # Pequeñas pausas para que la GUI se actualice entre pasos
        self.root.after(200, self._guardar_archivos)
        self.root.after(400, self._compilar)
        self.root.after(1800, self._simular)

    # Helpers y utilidades
    
    def _get_params(self):
        """Obtiene y valida los parámetros de entrada"""
        nombre = self.e_mod.get().strip() or "adder"
        # Limpiar nombre para evitar caracteres problemáticos
        nombre = re.sub(r'[^a-zA-Z0-9_]', '', nombre)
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
            num_t = 30
            
        return nombre, n, num_t
    
    def _log(self, msg, tag=None):
        """Registra mensajes en la consola con tags de color"""
        def _write():
            self.txt["consola"].insert(tk.END, str(msg) + "\n", tag or "")
            self.txt["consola"].see(tk.END)
            self.txt["consola"].update_idletasks()
        self.root.after(0, _write)

    def _entry_dark(self, parent, default):
        """Crea entradas de texto con estilo oscuro"""
        e = tk.Entry(parent, width=18, bg="#37474F", fg="white",
                     insertbackground="white", relief="flat",
                     font=("Courier", 10))
        e.insert(0, default)
        e.pack(padx=12, pady=(0, 2), anchor="w")
        return e

    def _setup_tags(self, w):
        """Configura estilos de texto para resaltado de sintaxis"""
        w.tag_configure("keyword", foreground="#569CD6")
        w.tag_configure("comment", foreground="#6A9955",
                         font=("Courier New", 10, "italic"))
        w.tag_configure("number",  foreground="#B5CEA8")
        w.tag_configure("macro",   foreground="#C586C0")
        w.tag_configure("modname", foreground="#4EC9B0",
                         font=("Courier New", 10, "bold"))
        w.tag_configure("string",  foreground="#CE9178")
    
    def _highlight(self, widget, mod_name):
        """Resalta la sintaxis del código Verilog"""
        content = widget.get("1.0", tk.END)
        for tag in ["keyword", "comment", "number", "macro", "modname", "string"]:
            widget.tag_remove(tag, "1.0", tk.END)

        patterns = [
            ("keyword", self.KEYWORDS),
            ("comment", r'//[^\n]*|/\*.*?\*/'),
            ("number",  r'\b\d+\'[bBhHoOdD][0-9a-fA-FxXzZ_]+|\b\d+\b'),
            ("macro",   r'`\w+'),
            ("modname", rf'\b({re.escape(mod_name)}|tb_{re.escape(mod_name)}|dut)\b'),
            ("string",  r'"[^"]*"'),
        ]
        
        for tag, pattern in patterns:
            try:
                for m in re.finditer(pattern, content, re.DOTALL):
                    s = f"1.0 + {m.start()} chars"
                    e = f"1.0 + {m.end()} chars"
                    widget.tag_add(tag, s, e)
            except re.error:
                continue  # Ignorar errores de expresión regular

    def _sel_dir(self):
        """Abre diálogo para seleccionar directorio de trabajo"""
        d = filedialog.askdirectory(title="Directorio de trabajo")
        if d:
            self.dir_trabajo.set(d)
    
    def _set_status(self, msg):
        """Actualiza la barra de estado"""
        self.root.after(0, lambda: self.status.set(msg))

    def _ejecutar_cmd(self, cmd, cwd, ejecutable_generado):
        """
        Ejecuta un comando externo en un hilo separado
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
                # Determinar el tag según el resultado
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
                f"     Para Icarus Verilog: https://steveicarus.github.io/iverilog/\n"
                f"     Para ModelSim: Instala ModelSim desde Intel FPGA website",
                "error"
            )
            self._set_status(f"{cmd[0]} no instalado")

        except subprocess.TimeoutExpired:
            self._log("   Timeout: el proceso superó 30 segundos.", "error")
            self._set_status("Timeout")


# Main
if __name__ == "__main__":
    root = tk.Tk()
    app = VLSIStudio(root)
    root.mainloop()