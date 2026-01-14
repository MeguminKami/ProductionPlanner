def get_yield_inputs(self):
    self.yield_inputs = {}
    for i, entry in enumerate(self.common_yield_inputs):
        try:
            self.yield_inputs[i + 1] = float(entry.get()) if entry.get() else 0
        except ValueError:
            self.yield_inputs[i + 1] = 0
    return self.yield_inputs


def calculate_fastest_plan(self):
    return


def calculate_Nday_plan(self):
    try:
        # Get all variables
        yield_data = self.get_yield_inputs()
        goal = float(self.quantity_entry.get())
        days = int(self.number_of_days_entry.get())
        t1_hours = float(self.shift1_entry.get())
        t2_hours = float(self.shift2_entry.get())
        t3_hours = float(self.shift3_entry.get())

        if not yield_data or goal <= 0:
            messagebox.showerror("Error", "Please enter valid values")
            return

        # Generate configurations following strict priority: T2 → T2+T3 → T2+T3+T1
        daily_configs = []

        # Try all operator combinations but enforce shift priority
        for ops_t2 in range(1, self.max_ops + 1):  # T2 must always be active (highest priority)
            for ops_t3 in range(0, self.max_ops + 1):  # T3 second priority
                for ops_t1 in range(0, self.max_ops + 1):  # T1 last resort

                    # Enforce priority logic:
                    # - If only T2 is needed, T3 and T1 must be 0
                    # - If T2+T3 is needed, T1 must be 0
                    # - T2+T3+T1 is allowed only if necessary

                    if ops_t3 == 0 and ops_t1 == 0:
                        # Single shift: T2 only
                        valid_config = True
                    elif ops_t3 > 0 and ops_t1 == 0:
                        # Two shifts: T2 + T3
                        valid_config = True
                    elif ops_t3 > 0 and ops_t1 > 0:
                        # Three shifts: T2 + T3 + T1
                        valid_config = True
                    else:
                        # Invalid: T2 + T1 without T3 (breaks priority)
                        valid_config = False

                    if valid_config:
                        daily_production = yield_data.get(ops_t2, 0) * t2_hours
                        active_shifts = [('T2', t2_hours, ops_t2)]

                        if ops_t3 > 0:
                            daily_production += yield_data.get(ops_t3, 0) * t3_hours
                            active_shifts.append(('T3', t3_hours, ops_t3))

                        if ops_t1 > 0:
                            daily_production += yield_data.get(ops_t1, 0) * t1_hours * 0.1  # Nerf T1 by 15%
                            active_shifts.append(('T1', t1_hours, ops_t1))

                        daily_configs.append({
                            'config': (ops_t1, ops_t2, ops_t3),
                            'production': daily_production,
                            'active_shifts': active_shifts
                        })

        best_plan = None
        min_remaining_time = float('inf')

        # Try each configuration
        for config in daily_configs:
            if config['production'] <= 0:
                continue

            # Calculate exact days needed
            days_needed = goal / config['production']

            if days_needed <= days:  # Must finish within N days
                full_days = int(days_needed)
                remaining_production = goal - (full_days * config['production'])

                # Calculate remaining time based on shift priority
                if remaining_production > 0:
                    # Find which shifts need to operate on the last day (T2 → T3 → T1)
                    last_day_production_needed = remaining_production
                    last_day_time = 0
                    used_shifts = []

                    for shift_name, shift_hours, ops_count in config['active_shifts']:
                        shift_production = yield_data.get(ops_count, 0) * shift_hours

                        if last_day_production_needed > 0:
                            if last_day_production_needed >= shift_production:
                                # Use full shift
                                last_day_time += shift_hours
                                last_day_production_needed -= shift_production
                                used_shifts.append((shift_name, shift_hours, True))  # Full shift
                            else:
                                # Use partial shift
                                partial_time = (last_day_production_needed / shift_production) * shift_hours
                                last_day_time += partial_time
                                used_shifts.append((shift_name, partial_time, False))  # Partial shift
                                last_day_production_needed = 0
                        else:
                            # This shift is not needed
                            used_shifts.append((shift_name, 0, False))

                    # Calculate total remaining time for active shifts
                    total_active_shift_time_per_day = sum(shift[1] for shift in config['active_shifts'])
                    total_time_N_days = days * total_active_shift_time_per_day
                    time_used = full_days * total_active_shift_time_per_day + last_day_time
                    remaining_time = total_time_N_days - time_used

                else:
                    # Production finishes exactly on a full day
                    total_active_shift_time_per_day = sum(shift[1] for shift in config['active_shifts'])
                    total_time_N_days = days * total_active_shift_time_per_day
                    time_used = full_days * total_active_shift_time_per_day
                    remaining_time = total_time_N_days - time_used
                    used_shifts = []

                if 0 <= remaining_time < min_remaining_time:
                    min_remaining_time = remaining_time
                    best_plan = {
                        'config': config,
                        'full_days': full_days,
                        'remaining_production': remaining_production,
                        'last_day_time': last_day_time if remaining_production > 0 else 0,
                        'time_used': time_used,
                        'remaining_time': remaining_time,
                        'used_shifts': used_shifts if remaining_production > 0 else [],
                        'active_shifts': config['active_shifts']
                    }

        # Display results
        if best_plan:
            result = f"🎯 PLANO DE {days} DIAS - META: {goal:,.0f} unidades\n"
            result += "=" * 50 + "\n\n"

            config = best_plan['config']['config']
            result += f"📋 CONFIGURAÇÃO DIÁRIA:\n"
            active_shifts_text = []
            for shift_name, shift_hours, ops_count in best_plan['active_shifts']:
                active_shifts_text.append(f"{shift_name}: {ops_count} ops ({shift_hours}h)")
            result += f"   {' | '.join(active_shifts_text)}\n"
            result += f"   Produção diária: {best_plan['config']['production']:,.0f} unidades\n\n"

            if best_plan['full_days'] > 0:
                result += f"📅 DIAS 1-{best_plan['full_days']}:\n"
                result += f"   Produção completa: {best_plan['full_days'] * best_plan['config']['production']:,.0f} unidades\n\n"

            if best_plan['remaining_production'] > 0:
                result += f"📅 DIA {best_plan['full_days'] + 1} (último - parcial):\n"
                result += f"   Produção necessária: {best_plan['remaining_production']:,.0f} unidades\n"
                result += f"   Turnos utilizados (prioridade T2→T3→T1):\n"
                for shift_name, time_used, is_full in best_plan['used_shifts']:
                    if time_used > 0:
                        status = "completo" if is_full else f"parcial ({time_used:.1f}h)"
                        result += f"     {shift_name}: {status}\n"
                result += "\n"

            total_active_time_per_day = sum(shift[1] for shift in best_plan['active_shifts'])
            result += f"⏱️ RESUMO:\n"
            result += f"   Produção termina em: {best_plan['full_days'] + (1 if best_plan['remaining_production'] > 0 else 0):.0f} dias\n"
            result += f"   Tempo usado (turnos ativos): {best_plan['time_used']:.1f}h\n"
            result += f"   Tempo restante (turnos ativos): {best_plan['remaining_time']:.1f}h\n"
            result += f"   Tempo total disponível ({days} dias): {days * total_active_time_per_day:.1f}h\n"
            result += f"   Meta atingida: {goal:,.0f} unidades ✅"

        else:
            result = f"❌ Não foi possível encontrar um plano viável para {days} dias com os parâmetros fornecidos."

        self.result_box.delete("1.0", "end")
        self.result_box.insert("1.0", result)

    except ValueError:
        messagebox.showerror("Error", "Please enter valid numbers for all fields")
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred: {str(e)}")
