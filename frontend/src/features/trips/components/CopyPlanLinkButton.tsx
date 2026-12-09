import LinkIcon from '@mui/icons-material/Link';
import { Button, Snackbar } from '@mui/material';
import { useState } from 'react';

import { savedPlanPath } from '../../../paths';

const SNACKBAR_HIDE_MS = 4000;

export function CopyPlanLinkButton({ planId }: { planId: string }) {
  const [message, setMessage] = useState<string | null>(null);
  const url = `${window.location.origin}${savedPlanPath(planId)}`;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setMessage('Link copied');
    } catch {
      // The clipboard API needs HTTPS or localhost, so show the link to copy by hand.
      setMessage(url);
    }
  };

  return (
    <>
      <Button size="small" startIcon={<LinkIcon />} onClick={() => void copy()} sx={{ alignSelf: 'flex-start' }}>
        Copy link to this plan
      </Button>
      <Snackbar
        open={message !== null}
        message={message}
        autoHideDuration={SNACKBAR_HIDE_MS}
        onClose={() => setMessage(null)}
      />
    </>
  );
}
