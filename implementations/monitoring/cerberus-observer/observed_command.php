<?php
// Fixed local command strings only; neither command nor target comes from SSH clients.
$observer_deadline_ns = hrtime(true) + 15000000000;
$observer_limit_failures = [];
function observed_command($command) {
    global $observer_deadline_ns, $observer_limit_failures;
    $remaining = ($observer_deadline_ns - hrtime(true)) / 1000000000;
    if ($remaining <= 0.05) {
        $observer_limit_failures[] = 'observation_deadline_exceeded';
        return ['ok' => false, 'value' => '', 'reason' => 'observation_deadline_exceeded'];
    }
    $duration = min(3.0, $remaining);
    $maximum = 196608;
    $pipes = [];
    $process = @proc_open(['/bin/timeout', '-k', '1', sprintf('%.3f', $duration), '/bin/sh', '-c', $command],
        [0 => ['file', '/dev/null', 'r'], 1 => ['pipe', 'w'], 2 => ['file', '/dev/null', 'w']], $pipes);
    if (!is_resource($process)) {
        $observer_limit_failures[] = 'command_not_started';
        return ['ok' => false, 'value' => '', 'reason' => 'command_not_started'];
    }
    stream_set_blocking($pipes[1], false);
    $value = '';
    $reason = null;
    $exit = -1;
    $deadline = hrtime(true) + (int)(($duration + 1.5) * 1000000000);
    try {
        while (true) {
            $part = fread($pipes[1], min(65536, max(1, $maximum + 1 - strlen($value))));
            if ($part !== false && $part !== '' && $reason === null) {
                $value .= $part;
                if (strlen($value) > $maximum) {
                    $reason = 'command_output_exceeded';
                    $value = '';
                    proc_terminate($process, 15);
                }
            }
            $status = proc_get_status($process);
            if (!$status['running']) {
                $exit = $status['exitcode'];
                // Drain the finite remainder after exit; keep the same output bound.
                $tail = stream_get_contents($pipes[1], $maximum + 1 - strlen($value));
                if ($reason === null && $tail !== false) $value .= $tail;
                if (strlen($value) > $maximum) { $reason = 'command_output_exceeded'; $value = ''; }
                break;
            }
            if (hrtime(true) >= $deadline) {
                $reason = $reason ?? 'command_deadline_exceeded';
                proc_terminate($process, 9);
                break;
            }
            usleep(5000);
        }
    } finally {
        fclose($pipes[1]);
        $closed = proc_close($process);
        if ($exit < 0) $exit = $closed;
    }
    if ($reason === null && in_array($exit, [124, 137], true)) $reason = 'command_deadline_exceeded';
    if ($reason !== null) {
        $observer_limit_failures[] = $reason;
        return ['ok' => false, 'value' => '', 'reason' => $reason];
    }
    return ['ok' => $exit === 0, 'value' => rtrim($value, "\r\n"), 'reason' => $exit === 0 ? null : 'command_failed'];
}

function complete_observation($data) {
    global $observer_limit_failures;
    $data['observation_limits'] = ['command_seconds' => 3, 'command_budget_seconds' => 15,
        'command_output_bytes' => 196608, 'kill_grace_seconds' => 1,
        'available' => count($observer_limit_failures) === 0,
        'failures' => array_values(array_unique($observer_limit_failures))];
    if (count($observer_limit_failures) > 0) {
        $data['available'] = false;
        $data['error'] = 'Native observation limit exceeded; incomplete results are unavailable.';
    }
    return $data;
}
